import re

import pytest

from app import create_app
from app.extensions import db
from app.models import Category, EmailLog, Order, Product, ProductView, User
from app.seed import seed_data


@pytest.fixture()
def app(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_CUSTOMER_EMAIL", "customer@example.com")
    monkeypatch.setenv("TEST_CUSTOMER_PASSWORD", "Customer@2027")
    monkeypatch.setenv("TEST_ADMIN_EMAIL", "admin@example.com")
    monkeypatch.setenv("TEST_ADMIN_PASSWORD", "Admin@2027")
    monkeypatch.setenv("MAIL_SERVER", "")
    monkeypatch.setenv("MAIL_USERNAME", "")
    monkeypatch.setenv("MAIL_PASSWORD", "")

    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-secret-key",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'shop-test.db').as_posix()}",
            "CSRF_ENABLED": False,
            "MAIL_SERVER": "",
            "MAIL_SUPPRESS_SEND": True,
        }
    )
    with app.app_context():
        db.create_all()
        seed_data()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


def login(client, username, password):
    return client.post(
        "/login",
        data={"username": username, "password": password},
        follow_redirects=True,
    )


def test_public_pages_and_search(client):
    assert client.get("/").status_code == 200
    assert "松果小铺" in client.get("/").get_data(as_text=True)

    response = client.get("/products?q=耳机", follow_redirects=True)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "云感无线蓝牙耳机" in html

    response = client.get("/products?q=完全不存在", follow_redirects=True)
    assert "没有找到相关商品" in response.get_data(as_text=True)


def test_register_login_logout(client, app):
    response = client.post(
        "/register",
        data={
            "username": "new_student",
            "email": "new_student@example.com",
            "password": "NewStudent@2027",
            "confirm_password": "NewStudent@2027",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "注册成功" in response.get_data(as_text=True)

    with app.app_context():
        user = User.query.filter_by(username="new_student").first()
        assert user is not None
        assert user.role == "customer"

    response = client.post("/logout", follow_redirects=True)
    assert response.status_code == 200

    response = client.get("/orders")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

    response = login(client, "test_customer", "Customer@2027")
    assert response.status_code == 200
    assert "我的订单" in response.get_data(as_text=True)


def test_customer_cart_checkout_pay_and_email(client, app):
    response = login(client, "test_customer", "Customer@2027")
    assert response.status_code == 200

    with app.app_context():
        product = Product.query.filter_by(name="云感无线蓝牙耳机").first()
        product_id = product.id
        original_stock = product.stock
        order_count_before = Order.query.count()

    response = client.post(
        f"/cart/add/{product_id}",
        data={"quantity": 2},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "已将" in response.get_data(as_text=True)

    response = client.get("/cart")
    assert response.status_code == 200
    assert "云感无线蓝牙耳机" in response.get_data(as_text=True)

    response = client.post(
        "/checkout",
        data={
            "shipping_name": "测试同学",
            "shipping_phone": "13800001234",
            "shipping_address": "广东省广州市松果大学 1 号宿舍",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "模拟支付" in response.get_data(as_text=True)

    with app.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        assert order is not None
        assert order.status == "pending_payment"
        assert Order.query.count() == order_count_before + 1
        order_id = order.id

    response = client.post(f"/orders/{order_id}/pay", follow_redirects=True)
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "支付成功" in html
    assert "已付款" in html

    with app.app_context():
        order = Order.query.get(order_id)
        assert order.status == "paid"
        assert order.paid_at is not None
        product = Product.query.get(product_id)
        assert product.stock == original_stock - 2

        email = (
            EmailLog.query.filter_by(order_id=order_id)
            .order_by(EmailLog.id.desc())
            .first()
        )
        assert email is not None
        assert email.status == "suppressed"
        assert "支付成功" in email.subject

    response = client.get("/orders")
    assert response.status_code == 200
    assert "支付成功" not in response.get_data(as_text=True)  # 订单列表不展示邮件正文


def test_cancel_pending_order(client, app):
    assert login(client, "test_customer", "Customer@2027").status_code == 200

    with app.app_context():
        product = Product.query.filter_by(name="极简牛皮纸笔记本").first()
        product_id = product.id

    client.post(f"/cart/add/{product_id}", data={"quantity": 1})
    client.post(
        "/checkout",
        data={
            "shipping_name": "测试同学",
            "shipping_phone": "13800001234",
            "shipping_address": "广东省广州市松果大学 1 号宿舍",
        },
    )

    with app.app_context():
        order = Order.query.order_by(Order.id.desc()).first()
        order_id = order.id
        assert order.status == "pending_payment"

    response = client.post(f"/orders/{order_id}/cancel", follow_redirects=True)
    assert response.status_code == 200
    assert "已取消" in response.get_data(as_text=True)

    with app.app_context():
        order = Order.query.get(order_id)
        assert order.status == "cancelled"


def test_admin_crud_stats_and_order_status(client, app):
    # 普通顾客访问后台应被拒绝
    assert login(client, "test_customer", "Customer@2027").status_code == 200
    response = client.get("/admin")
    assert response.status_code == 403

    client.post("/logout")
    response = login(client, "test_admin", "Admin@2027")
    assert response.status_code == 200
    assert "管理后台" in response.get_data(as_text=True)

    response = client.get("/admin")
    assert response.status_code == 200
    assert "总销售额" in response.get_data(as_text=True)

    with app.app_context():
        category = Category.query.first()
        category_id = category.id
        paid_order = Order.query.filter_by(status="paid").first()
        assert paid_order is not None
        paid_order_id = paid_order.id

    # 新增商品
    response = client.post(
        "/admin/products/new",
        data={
            "name": "自动化测试商品",
            "category_id": str(category_id),
            "price": "12.34",
            "stock": "5",
            "description": "用于验证管理员商品管理流程。",
            "image_url": "/static/img/p1.svg",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "已添加" in response.get_data(as_text=True)

    with app.app_context():
        created = Product.query.filter_by(name="自动化测试商品").first()
        assert created is not None
        created_id = created.id

    # 编辑商品
    response = client.post(
        f"/admin/products/{created_id}/edit",
        data={
            "name": "自动化测试商品-已修改",
            "category_id": str(category_id),
            "price": "20.00",
            "stock": "8",
            "description": "修改后的商品描述。",
            "image_url": "/static/img/p1.svg",
            "is_active": "on",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "已更新" in response.get_data(as_text=True)

    with app.app_context():
        updated = Product.query.get(created_id)
        assert updated.name == "自动化测试商品-已修改"
        assert str(updated.price) == "20.00"

    # 删除商品
    response = client.post(
        f"/admin/products/{created_id}/delete", follow_redirects=True
    )
    assert response.status_code == 200
    assert "已删除" in response.get_data(as_text=True)

    with app.app_context():
        assert Product.query.get(created_id) is None

    # 订单发货并验证发货邮件
    response = client.post(
        f"/admin/orders/{paid_order_id}/status",
        data={"status": "shipped"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "已发货" in response.get_data(as_text=True)

    with app.app_context():
        order = Order.query.get(paid_order_id)
        assert order.status == "shipped"
        email = (
            EmailLog.query.filter_by(order_id=paid_order_id)
            .order_by(EmailLog.id.desc())
            .first()
        )
        assert email is not None
        assert "已发货" in email.subject

    response = client.post(
        f"/admin/orders/{paid_order_id}/status",
        data={"status": "completed"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    response = client.get("/admin/emails")
    assert response.status_code == 200
    assert "邮件记录" in response.get_data(as_text=True)

    response = client.get("/admin/orders?status=shipped")
    assert response.status_code == 200


def test_unauthorized_admin_and_cart(client):
    response = client.get("/admin")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]

    response = client.get("/cart")
    assert response.status_code == 302
    assert "/login" in response.headers["Location"]


def test_detail_and_admin_forms_render(client, app):
    with app.app_context():
        product_id = Product.query.first().id

    assert client.get(f"/product/{product_id}").status_code == 200
    assert client.get("/product/999999").status_code == 404
    assert client.get("/login").status_code == 200
    assert client.get("/register").status_code == 200

    assert login(client, "test_admin", "Admin@2027").status_code == 200
    assert client.get("/admin/products/new").status_code == 200
    assert client.get(f"/admin/products/{product_id}/edit").status_code == 200
    assert client.get("/admin/orders").status_code == 200
    assert client.get("/admin/emails").status_code == 200


def test_browse_log_and_admin_customers(client, app):
    assert login(client, "test_customer", "Customer@2027").status_code == 200

    with app.app_context():
        products = Product.query.order_by(Product.id).limit(2).all()
        product_ids = [p.id for p in products]
        product_names = [p.name for p in products]
        customer = User.query.filter_by(username="test_customer").first()
        customer_id = customer.id

    for product_id in product_ids:
        assert client.get(f"/product/{product_id}").status_code == 200

    with app.app_context():
        views = ProductView.query.filter_by(user_id=customer_id).all()
        assert len(views) == 2
        assert {v.product_name for v in views} == set(product_names)

    client.post("/logout")
    assert login(client, "test_admin", "Admin@2027").status_code == 200
    response = client.get("/admin/customers")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "test_customer" in html
    assert "客户管理" in html

    response = client.get(f"/admin/customers/{customer_id}")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    assert "浏览日志" in html
    assert "购买日志" in html
    assert product_names[0] in html


def test_csrf_protection(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "csrf-test-secret",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{(tmp_path / 'csrf-test.db').as_posix()}",
            "CSRF_ENABLED": True,
            "MAIL_SERVER": "",
            "MAIL_SUPPRESS_SEND": True,
        }
    )
    with app.app_context():
        db.create_all()
        seed_data()

    client = app.test_client()
    response = client.post(
        "/login",
        data={"username": "test_customer", "password": "Customer@2027"},
    )
    assert response.status_code == 400

    login_page = client.get("/login").get_data(as_text=True)
    match = re.search(r'name="csrf_token" value="([^"]+)"', login_page)
    assert match is not None
    response = client.post(
        "/login",
        data={
            "username": "test_customer",
            "password": "Customer@2027",
            "csrf_token": match.group(1),
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert "我的订单" in response.get_data(as_text=True)

    # 已登录时，缺少 CSRF token 的 POST 仍应被拒绝
    response = client.post(f"/cart/add/1", data={"quantity": 1})
    assert response.status_code == 400

