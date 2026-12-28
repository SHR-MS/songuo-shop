from datetime import datetime
from decimal import Decimal

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import or_

from .email_utils import send_order_email
from .extensions import db
from .models import (
    CartItem,
    Category,
    Order,
    OrderItem,
    OrderStatusLog,
    Product,
    ProductView,
)
from .utils import generate_order_no

shop_bp = Blueprint("shop", __name__)


def _cart_items():
    return (
        CartItem.query.filter_by(user_id=current_user.id)
        .order_by(CartItem.id)
        .all()
    )


def _cart_total(items):
    return sum((item.subtotal for item in items), Decimal("0.00"))


def _flash_email_result(status, error):
    if status == "sent":
        flash("订单确认邮件已发送。", "success")
    elif status == "suppressed":
        flash("订单已处理成功。当前未配置 SMTP，邮件已记录但未实际发送。", "warning")
    else:
        flash(f"订单已处理成功，但邮件发送失败：{error}", "warning")


@shop_bp.route("/")
def home():
    categories = Category.query.order_by(Category.id).all()
    products = (
        Product.query.filter_by(is_active=True)
        .order_by(Product.id.desc())
        .limit(8)
        .all()
    )
    return render_template("home.html", categories=categories, products=products)


@shop_bp.route("/products")
def products():
    q = (request.args.get("q") or "").strip()
    category_id = request.args.get("category", type=int)

    query = Product.query.filter_by(is_active=True)
    if q:
        like = f"%{q}%"
        query = query.filter(
            or_(Product.name.ilike(like), Product.description.ilike(like))
        )

    selected_category = None
    if category_id:
        selected_category = Category.query.get(category_id)
        if selected_category:
            query = query.filter_by(category_id=selected_category.id)

    product_list = query.order_by(Product.id.desc()).all()
    categories = Category.query.order_by(Category.id).all()
    return render_template(
        "products.html",
        products=product_list,
        categories=categories,
        q=q,
        selected_category=selected_category,
    )


@shop_bp.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()

    # 已登录顾客浏览商品时记录一条浏览日志，供管理员在“客户管理”中查看
    if current_user.is_authenticated:
        db.session.add(
            ProductView(
                user_id=current_user.id,
                product_id=product.id,
                product_name=product.name,
            )
        )
        db.session.commit()

    related = Product.query.filter(
        Product.is_active.is_(True),
        Product.category_id == product.category_id,
        Product.id != product.id,
    ).limit(4).all()
    return render_template("product_detail.html", product=product, related=related)


@shop_bp.route("/cart")
@login_required
def cart():
    items = _cart_items()
    return render_template("cart.html", items=items, total=_cart_total(items))


@shop_bp.route("/cart/add/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = Product.query.filter_by(id=product_id, is_active=True).first_or_404()

    if not current_user.is_authenticated:
        flash("请先登录后再加入购物车。", "info")
        return redirect(
            url_for(
                "auth.login",
                next=url_for("shop.product_detail", product_id=product.id),
            )
        )

    try:
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1
    quantity = max(1, min(quantity, 99))

    if product.stock <= 0:
        flash(f"“{product.name}”暂时缺货。", "warning")
        return redirect(url_for("shop.product_detail", product_id=product.id))

    item = CartItem.query.filter_by(
        user_id=current_user.id, product_id=product.id
    ).first()
    new_quantity = (item.quantity if item else 0) + quantity
    if new_quantity > product.stock:
        flash(
            f"“{product.name}”库存只有 {product.stock} 件，购物车中已有 {item.quantity if item else 0} 件。",
            "warning",
        )
        return redirect(url_for("shop.product_detail", product_id=product.id))

    if item:
        item.quantity = new_quantity
    else:
        db.session.add(
            CartItem(user_id=current_user.id, product_id=product.id, quantity=quantity)
        )
    db.session.commit()
    flash(f"已将“{product.name}”加入购物车。", "success")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/update/<int:item_id>", methods=["POST"])
@login_required
def update_cart(item_id):
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    try:
        quantity = int(request.form.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = 1

    if item.product is None or not item.product.is_active:
        db.session.delete(item)
        db.session.commit()
        flash("商品已下架，已从购物车移除。", "warning")
        return redirect(url_for("shop.cart"))

    if quantity <= 0:
        db.session.delete(item)
        db.session.commit()
        flash("已从购物车移除该商品。", "info")
        return redirect(url_for("shop.cart"))

    if quantity > item.product.stock:
        flash(
            f"“{item.product.name}”库存只有 {item.product.stock} 件，已调整购买数量。",
            "warning",
        )
        quantity = item.product.stock

    if quantity <= 0:
        db.session.delete(item)
        db.session.commit()
        flash("商品暂时缺货，已从购物车移除。", "warning")
        return redirect(url_for("shop.cart"))

    item.quantity = quantity
    db.session.commit()
    flash("购物车数量已更新。", "success")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/cart/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_from_cart(item_id):
    item = CartItem.query.filter_by(id=item_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("已从购物车移除该商品。", "info")
    return redirect(url_for("shop.cart"))


@shop_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    items = _cart_items()
    if not items:
        flash("购物车是空的，先去挑几件喜欢的商品吧。", "info")
        return redirect(url_for("shop.products"))

    # 清理已下架商品
    removed = False
    for item in list(items):
        if item.product is None or not item.product.is_active:
            name = item.product.name if item.product else "已删除商品"
            db.session.delete(item)
            removed = True
            flash(f"“{name}”已下架，已从购物车移除。", "warning")
    if removed:
        db.session.commit()
        items = _cart_items()
        if not items:
            return redirect(url_for("shop.cart"))

    # 库存检查
    for item in items:
        if item.quantity > item.product.stock:
            flash(
                f"“{item.product.name}”库存只剩 {item.product.stock} 件，请调整数量后再结算。",
                "warning",
            )
            return redirect(url_for("shop.cart"))

    total = _cart_total(items)

    if request.method == "POST":
        form_data = request.form
        shipping_name = (form_data.get("shipping_name") or "").strip()
        shipping_phone = (form_data.get("shipping_phone") or "").strip()
        shipping_address = (form_data.get("shipping_address") or "").strip()

        errors = []
        if len(shipping_name) < 2:
            errors.append("请填写收货人姓名。")
        if len(shipping_phone) < 5 or len(shipping_phone) > 30:
            errors.append("请填写有效的联系电话。")
        if len(shipping_address) < 5:
            errors.append("请填写详细的收货地址。")

        if errors:
            for error in errors:
                flash(error, "error")
        else:
            order = Order(
                order_no=generate_order_no(),
                user_id=current_user.id,
                total_amount=total,
                status="pending_payment",
                shipping_name=shipping_name,
                shipping_phone=shipping_phone,
                shipping_address=shipping_address,
            )
            db.session.add(order)
            db.session.flush()

            for item in items:
                order.items.append(
                    OrderItem(
                        product_id=item.product_id,
                        product_name=item.product.name,
                        product_price=item.product.price,
                        quantity=item.quantity,
                        subtotal=item.subtotal,
                    )
                )
            order.logs.append(
                OrderStatusLog(status="pending_payment", note="订单已创建，等待付款")
            )
            for item in items:
                db.session.delete(item)
            db.session.commit()
            flash("订单已创建，请完成模拟支付。", "success")
            return redirect(url_for("shop.pay_order", order_id=order.id))
    else:
        form_data = {}

    return render_template(
        "checkout.html", items=items, total=total, form_data=form_data
    )


@shop_bp.route("/orders")
@login_required
def orders():
    order_list = (
        Order.query.filter_by(user_id=current_user.id)
        .order_by(Order.created_at.desc())
        .all()
    )
    return render_template("orders.html", orders=order_list)


@shop_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id):
    order = Order.query.filter_by(
        id=order_id, user_id=current_user.id
    ).first_or_404()
    return render_template("order_detail.html", order=order)


@shop_bp.route("/orders/<int:order_id>/pay", methods=["GET", "POST"])
@login_required
def pay_order(order_id):
    order = Order.query.filter_by(
        id=order_id, user_id=current_user.id
    ).first_or_404()

    if order.status != "pending_payment":
        if order.status in {"paid", "shipped", "completed"}:
            flash("该订单已经支付。", "info")
        elif order.status == "cancelled":
            flash("该订单已取消，无法支付。", "warning")
        return redirect(url_for("shop.order_detail", order_id=order.id))

    if request.method == "POST":
        for item in order.items:
            if (
                item.product is None
                or not item.product.is_active
                or item.product.stock < item.quantity
            ):
                flash("商品库存不足或已下架，暂时无法完成支付。", "error")
                return redirect(url_for("shop.order_detail", order_id=order.id))

        for item in order.items:
            item.product.stock -= item.quantity
        order.status = "paid"
        order.paid_at = datetime.now()
        order.logs.append(OrderStatusLog(status="paid", note="模拟支付成功"))
        db.session.commit()

        email_status, email_error = send_order_email(order, "paid")
        flash("支付成功（模拟支付），订单已确认。", "success")
        _flash_email_result(email_status, email_error)
        return redirect(url_for("shop.order_detail", order_id=order.id))

    return render_template("order_pay.html", order=order)


@shop_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id):
    order = Order.query.filter_by(
        id=order_id, user_id=current_user.id
    ).first_or_404()
    if order.status != "pending_payment":
        flash("只有待付款订单可以取消。", "warning")
    else:
        order.status = "cancelled"
        order.logs.append(OrderStatusLog(status="cancelled", note="顾客取消订单"))
        db.session.commit()
        flash("订单已取消。", "info")
    return redirect(url_for("shop.order_detail", order_id=order.id))
