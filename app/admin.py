from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func

from .constants import (
    ORDER_STATUS_LABELS,
    ORDER_TRANSITIONS,
    SALES_STATUSES,
)
from .email_utils import send_order_email
from .extensions import db, login_manager
from .models import (
    CartItem,
    Category,
    EmailLog,
    Order,
    OrderItem,
    OrderStatusLog,
    Product,
    ProductView,
    User,
)

admin_bp = Blueprint("admin", __name__)


@admin_bp.before_request
def require_admin():
    if not current_user.is_authenticated:
        return login_manager.unauthorized()
    if not current_user.is_admin:
        abort(403)


def _flash_email_result(status, error):
    if status == "sent":
        flash("发货邮件已发送。", "success")
    elif status == "suppressed":
        flash("当前未配置 SMTP，发货邮件只记录、未实际发送。", "warning")
    else:
        flash(f"发货邮件发送失败：{error}", "warning")


def _product_form_data(product=None):
    if product is None:
        return {
            "name": "",
            "category_id": "",
            "price": "",
            "stock": 0,
            "description": "",
            "image_url": "",
            "is_active": True,
        }
    return {
        "name": product.name,
        "category_id": product.category_id,
        "price": f"{product.price:.2f}",
        "stock": product.stock,
        "description": product.description,
        "image_url": product.image_url,
        "is_active": product.is_active,
    }


def _parse_product_form(form):
    form_data = form
    errors = []

    name = (form.get("name") or "").strip()
    if not name:
        errors.append("商品名称不能为空。")
    elif len(name) > 120:
        errors.append("商品名称不能超过 120 个字符。")

    category_id = form.get("category_id", type=int)
    category = Category.query.get(category_id) if category_id else None
    if category is None:
        errors.append("请选择有效的商品分类。")

    price = None
    try:
        price = Decimal((form.get("price") or "").strip())
        if price <= 0 or price > Decimal("99999999.99"):
            errors.append("商品价格必须大于 0。")
        else:
            price = price.quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        errors.append("请输入有效的商品价格，例如 99.00。")

    stock = None
    try:
        stock = int(form.get("stock") or 0)
        if stock < 0 or stock > 1000000:
            errors.append("库存数量必须在 0～1000000 之间。")
    except (TypeError, ValueError):
        errors.append("请输入有效的库存数量。")

    description = (form.get("description") or "").strip()
    image_url = (form.get("image_url") or "").strip() or "/static/img/placeholder.svg"
    if len(image_url) > 255:
        errors.append("商品图片地址过长。")

    is_active = "is_active" in form
    return {
        "name": name,
        "category": category,
        "price": price,
        "stock": stock,
        "description": description,
        "image_url": image_url,
        "is_active": is_active,
        "errors": errors,
    }


@admin_bp.route("/", strict_slashes=False)
def dashboard():
    sales_orders = Order.query.filter(Order.status.in_(SALES_STATUSES)).all()
    total_revenue = sum(
        (order.total_amount or Decimal("0.00") for order in sales_orders),
        Decimal("0.00"),
    )
    total_sales_orders = len(sales_orders)
    avg_order_value = (
        total_revenue / total_sales_orders
        if total_sales_orders
        else Decimal("0.00")
    )

    paid_to_ship = Order.query.filter_by(status="paid").count()
    pending_payment = Order.query.filter_by(status="pending_payment").count()
    customer_count = User.query.filter_by(role="customer").count()
    product_count = Product.query.count()
    active_product_count = Product.query.filter_by(is_active=True).count()

    top_rows = (
        db.session.query(
            OrderItem.product_name.label("name"),
            func.sum(OrderItem.quantity).label("quantity"),
            func.sum(OrderItem.subtotal).label("revenue"),
        )
        .join(Order, OrderItem.order_id == Order.id)
        .filter(Order.status.in_(SALES_STATUSES))
        .group_by(OrderItem.product_name)
        .order_by(func.sum(OrderItem.subtotal).desc())
        .limit(6)
        .all()
    )
    top_products = [
        {
            "name": row.name,
            "quantity": int(row.quantity or 0),
            "revenue": row.revenue or Decimal("0.00"),
        }
        for row in top_rows
    ]
    max_top_revenue = max(
        (float(row["revenue"]) for row in top_products), default=0.0
    )
    for row in top_products:
        row["pct"] = (
            round(float(row["revenue"]) / max_top_revenue * 100, 1)
            if max_top_revenue
            else 0.0
        )

    today = datetime.now().date()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    daily_amounts = {day: Decimal("0.00") for day in days}
    for order in sales_orders:
        if order.paid_at:
            day = order.paid_at.date()
            if day in daily_amounts:
                daily_amounts[day] += order.total_amount or Decimal("0.00")
    max_daily = max(daily_amounts.values(), default=Decimal("0.00"))
    daily_rows = [
        {
            "date": day,
            "amount": amount,
            "pct": (
                round(float(amount / max_daily * 100), 1) if max_daily else 0.0
            ),
        }
        for day, amount in daily_amounts.items()
    ]

    status_counts = dict(
        db.session.query(Order.status, func.count(Order.id))
        .group_by(Order.status)
        .all()
    )
    recent_orders = Order.query.order_by(Order.created_at.desc()).limit(6).all()

    return render_template(
        "admin/dashboard.html",
        total_revenue=total_revenue,
        total_sales_orders=total_sales_orders,
        avg_order_value=avg_order_value,
        paid_to_ship=paid_to_ship,
        pending_payment=pending_payment,
        customer_count=customer_count,
        product_count=product_count,
        active_product_count=active_product_count,
        top_products=top_products,
        daily_rows=daily_rows,
        status_counts=status_counts,
        recent_orders=recent_orders,
        order_statuses=ORDER_STATUS_LABELS,
    )


# ---------- 商品管理 ----------
@admin_bp.route("/products")
def products():
    q = (request.args.get("q") or "").strip()
    query = Product.query
    if q:
        like = f"%{q}%"
        query = query.filter(Product.name.ilike(like))
    product_list = query.order_by(Product.id.desc()).all()
    return render_template("admin/products.html", products=product_list, q=q)


@admin_bp.route("/products/new", methods=["GET", "POST"])
def product_new():
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        parsed = _parse_product_form(request.form)
        if parsed["errors"]:
            for error in parsed["errors"]:
                flash(error, "error")
            return render_template(
                "admin/product_form.html",
                product=None,
                categories=categories,
                form_data=request.form,
                is_new=True,
            )
        product = Product()
        product.name = parsed["name"]
        product.category = parsed["category"]
        product.price = parsed["price"]
        product.stock = parsed["stock"]
        product.description = parsed["description"]
        product.image_url = parsed["image_url"]
        product.is_active = parsed["is_active"]
        db.session.add(product)
        db.session.commit()
        flash(f"商品“{product.name}”已添加。", "success")
        return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=None,
        categories=categories,
        form_data=_product_form_data(),
        is_new=True,
    )


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
def product_edit(product_id):
    product = Product.query.get_or_404(product_id)
    categories = Category.query.order_by(Category.name).all()
    if request.method == "POST":
        parsed = _parse_product_form(request.form)
        if parsed["errors"]:
            for error in parsed["errors"]:
                flash(error, "error")
            return render_template(
                "admin/product_form.html",
                product=product,
                categories=categories,
                form_data=request.form,
                is_new=False,
            )
        product.name = parsed["name"]
        product.category = parsed["category"]
        product.price = parsed["price"]
        product.stock = parsed["stock"]
        product.description = parsed["description"]
        product.image_url = parsed["image_url"]
        product.is_active = parsed["is_active"]
        db.session.commit()
        flash(f"商品“{product.name}”已更新。", "success")
        return redirect(url_for("admin.products"))

    return render_template(
        "admin/product_form.html",
        product=product,
        categories=categories,
        form_data=_product_form_data(product),
        is_new=False,
    )


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
def product_delete(product_id):
    product = Product.query.get_or_404(product_id)
    name = product.name
    # 保留历史订单中的商品快照；清理购物车中的引用
    OrderItem.query.filter_by(product_id=product.id).update(
        {"product_id": None}, synchronize_session=False
    )
    ProductView.query.filter_by(product_id=product.id).update(
        {"product_id": None}, synchronize_session=False
    )
    CartItem.query.filter_by(product_id=product.id).delete(synchronize_session=False)
    db.session.delete(product)
    db.session.commit()
    flash(f"商品“{name}”已删除。", "info")
    return redirect(url_for("admin.products"))


# ---------- 订单管理 ----------
@admin_bp.route("/orders")
def orders():
    status = request.args.get("status") or ""
    query = Order.query
    if status in ORDER_STATUS_LABELS:
        query = query.filter_by(status=status)
    else:
        status = ""
    order_list = query.order_by(Order.created_at.desc()).all()
    status_counts = dict(
        db.session.query(Order.status, func.count(Order.id))
        .group_by(Order.status)
        .all()
    )
    return render_template(
        "admin/orders.html",
        orders=order_list,
        current_status=status,
        status_counts=status_counts,
        statuses=ORDER_STATUS_LABELS,
    )


@admin_bp.route("/orders/<int:order_id>")
def order_detail(order_id):
    order = Order.query.get_or_404(order_id)
    return render_template(
        "admin/order_detail.html",
        order=order,
        next_statuses=ORDER_TRANSITIONS.get(order.status, []),
    )


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
def order_status(order_id):
    order = Order.query.get_or_404(order_id)
    new_status = request.form.get("status") or ""
    allowed = ORDER_TRANSITIONS.get(order.status, [])
    if new_status not in allowed:
        flash("不允许的订单状态变更。", "error")
        return redirect(url_for("admin.order_detail", order_id=order.id))

    now = datetime.now()
    email_needed = False
    if new_status == "shipped":
        order.status = "shipped"
        order.shipped_at = now
        order.logs.append(OrderStatusLog(status="shipped", note="管理员确认发货"))
        email_needed = True
    elif new_status == "completed":
        order.status = "completed"
        order.completed_at = now
        order.logs.append(OrderStatusLog(status="completed", note="管理员确认订单完成"))
    elif new_status == "cancelled":
        order.status = "cancelled"
        order.logs.append(OrderStatusLog(status="cancelled", note="管理员取消订单"))

    db.session.commit()
    flash(
        f"订单 {order.order_no} 状态已更新为“{ORDER_STATUS_LABELS.get(new_status, new_status)}”。",
        "success",
    )
    if email_needed:
        email_status, email_error = send_order_email(order, "shipped")
        _flash_email_result(email_status, email_error)
    return redirect(url_for("admin.order_detail", order_id=order.id))


# ---------- 客户管理与浏览/购买日志 ----------
@admin_bp.route("/customers")
def customers():
    customer_list = (
        User.query.filter_by(role="customer")
        .order_by(User.created_at.desc())
        .all()
    )
    order_counts = dict(
        db.session.query(Order.user_id, func.count(Order.id))
        .group_by(Order.user_id)
        .all()
    )
    spend_rows = (
        db.session.query(
            Order.user_id, func.coalesce(func.sum(Order.total_amount), 0)
        )
        .filter(Order.status.in_(SALES_STATUSES))
        .group_by(Order.user_id)
        .all()
    )
    spend = {row[0]: row[1] for row in spend_rows}
    view_counts = dict(
        db.session.query(ProductView.user_id, func.count(ProductView.id))
        .group_by(ProductView.user_id)
        .all()
    )
    return render_template(
        "admin/customers.html",
        customers=customer_list,
        order_counts=order_counts,
        spend=spend,
        view_counts=view_counts,
    )


@admin_bp.route("/customers/<int:user_id>")
def customer_detail(user_id):
    user = User.query.get_or_404(user_id)
    order_list = (
        Order.query.filter_by(user_id=user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    total_spent = sum(
        (
            order.total_amount or Decimal("0.00")
            for order in order_list
            if order.status in SALES_STATUSES
        ),
        Decimal("0.00"),
    )
    views = (
        ProductView.query.filter_by(user_id=user.id)
        .order_by(ProductView.viewed_at.desc())
        .limit(100)
        .all()
    )
    return render_template(
        "admin/customer_detail.html",
        customer=user,
        orders=order_list,
        views=views,
        total_spent=total_spent,
    )


# ---------- 邮件记录 ----------
@admin_bp.route("/emails")
def emails():
    logs = EmailLog.query.order_by(EmailLog.created_at.desc()).limit(100).all()
    return render_template("admin/emails.html", logs=logs)
