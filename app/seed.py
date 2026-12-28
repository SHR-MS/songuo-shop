import os
from datetime import datetime, timedelta
from decimal import Decimal

from .extensions import db
from .models import Category, Order, OrderItem, OrderStatusLog, Product, User


CATEGORY_NAMES = ["数码", "服饰", "家居", "食品", "文具"]

PRODUCTS = [
    {
        "name": "云感无线蓝牙耳机",
        "category": "数码",
        "price": "199.00",
        "stock": 35,
        "image_url": "/static/img/p1.svg",
        "description": "轻量化半入耳设计，支持蓝牙 5.3 与低延迟模式。\n适合通勤、网课和日常听歌，单次续航约 6 小时，搭配充电盒可用一整天。",
    },
    {
        "name": "极光智能手表",
        "category": "数码",
        "price": "399.00",
        "stock": 20,
        "image_url": "/static/img/p2.svg",
        "description": "1.9 英寸高清屏幕，支持心率、睡眠与运动记录。\n内置多种运动模式，续航约 7 天，适合课程表提醒与日常健康管理。",
    },
    {
        "name": "便携手持蓝牙音箱",
        "category": "数码",
        "price": "159.00",
        "stock": 28,
        "image_url": "/static/img/p3.svg",
        "description": "手掌大小的复古音箱，支持蓝牙与 TF 卡播放。\nIPX5 防泼水，宿舍、野餐和社团活动都能轻松使用。",
    },
    {
        "name": "城市轻旅帆布双肩包",
        "category": "服饰",
        "price": "129.00",
        "stock": 40,
        "image_url": "/static/img/p4.svg",
        "description": "加厚帆布面料，15.6 英寸电脑独立仓。\n分区合理，适合上课、通勤和周末短途出行。",
    },
    {
        "name": "纯棉落肩基础 T 恤",
        "category": "服饰",
        "price": "79.00",
        "stock": 80,
        "image_url": "/static/img/p5.svg",
        "description": "260g 精梳棉，宽松落肩版型，亲肤透气。\n基础纯色设计，单穿或叠穿都很合适。",
    },
    {
        "name": "复古慢跑休闲鞋",
        "category": "服饰",
        "price": "269.00",
        "stock": 24,
        "image_url": "/static/img/p6.svg",
        "description": "复古拼色鞋面，透气网布内里，轻质防滑大底。\n日常步行、校园通勤和轻运动都舒适。",
    },
    {
        "name": "暖光木质台灯",
        "category": "家居",
        "price": "149.00",
        "stock": 30,
        "image_url": "/static/img/p7.svg",
        "description": "天然榉木底座，三档暖光调节，无频闪护眼。\n适合书桌阅读和宿舍床头使用。",
    },
    {
        "name": "手作釉面陶瓷马克杯",
        "category": "家居",
        "price": "59.00",
        "stock": 60,
        "image_url": "/static/img/p8.svg",
        "description": "手工釉面杯身，每只杯子的纹理都略有不同。\n350ml 容量，适合咖啡、茶和日常饮水。",
    },
    {
        "name": "原木桌面收纳盒",
        "category": "家居",
        "price": "89.00",
        "stock": 45,
        "image_url": "/static/img/p9.svg",
        "description": "多层分区设计，可收纳文具、数据线与小物件。\n原木色外观，让书桌保持清爽有序。",
    },
    {
        "name": "山谷手冲咖啡豆",
        "category": "食品",
        "price": "89.00",
        "stock": 50,
        "image_url": "/static/img/p10.svg",
        "description": "中度烘焙，带有柑橘与坚果风味，每袋 250g。\n建议使用 90℃ 左右水温，手冲萃取风味更干净。",
    },
    {
        "name": "每日坚果分享礼盒",
        "category": "食品",
        "price": "119.00",
        "stock": 36,
        "image_url": "/static/img/p11.svg",
        "description": "多种坚果与果干独立小包装，方便携带。\n适合课间加餐、宿舍分享和节日伴手礼。",
    },
    {
        "name": "极简牛皮纸笔记本",
        "category": "文具",
        "price": "39.00",
        "stock": 100,
        "image_url": "/static/img/p12.svg",
        "description": "A5 尺寸，100g 顺滑纸张，可平摊书写。\n牛皮纸封面搭配裸脊装订，适合做课堂笔记和手账。",
    },
]


def _seed_categories():
    categories = {}
    for name in CATEGORY_NAMES:
        category = Category.query.filter_by(name=name).first()
        if category is None:
            category = Category(name=name)
            db.session.add(category)
            db.session.flush()
        categories[name] = category
    return categories


def _seed_products(categories):
    products = {}
    for item in PRODUCTS:
        product = Product.query.filter_by(name=item["name"]).first()
        if product is None:
            product = Product(
                name=item["name"],
                category=categories[item["category"]],
                price=Decimal(item["price"]),
                stock=item["stock"],
                image_url=item["image_url"],
                description=item["description"],
                is_active=True,
            )
            db.session.add(product)
            db.session.flush()
        products[item["name"]] = product
    return products


def _get_or_create_user(username, email, password, role):
    user = User.query.filter_by(username=username).first()
    if user is not None:
        return user
    user = User(username=username, email=email, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.flush()
    return user


def _seed_users():
    customer = _get_or_create_user(
        "test_customer",
        os.environ.get("TEST_CUSTOMER_EMAIL", "test_customer@example.com").strip().lower()
        or "test_customer@example.com",
        os.environ.get("TEST_CUSTOMER_PASSWORD", "Customer@2027"),
        "customer",
    )
    admin = _get_or_create_user(
        "test_admin",
        os.environ.get("TEST_ADMIN_EMAIL", "test_admin@example.com").strip().lower()
        or "test_admin@example.com",
        os.environ.get("TEST_ADMIN_PASSWORD", "Admin@2027"),
        "admin",
    )
    return {"customer": customer, "admin": admin}


def _seed_demo_orders(customer, products):
    if Order.query.count() > 0:
        return

    now = datetime.now()
    demo_data = [
        {
            "order_no": "DEMO-0001",
            "status": "completed",
            "days_ago": 6,
            "items": [("云感无线蓝牙耳机", 1), ("手作釉面陶瓷马克杯", 2), ("极简牛皮纸笔记本", 1)],
            "shipping_address": "广东省广州市 · 松果大学学生宿舍 3 栋 302",
            "shipping_phone": "13800000001",
        },
        {
            "order_no": "DEMO-0002",
            "status": "shipped",
            "days_ago": 3,
            "items": [("城市轻旅帆布双肩包", 1), ("纯棉落肩基础 T 恤", 2), ("每日坚果分享礼盒", 1)],
            "shipping_address": "广东省广州市 · 松果大学学生宿舍 5 栋 108",
            "shipping_phone": "13800000002",
        },
        {
            "order_no": "DEMO-0003",
            "status": "paid",
            "days_ago": 1,
            "items": [("暖光木质台灯", 1), ("山谷手冲咖啡豆", 1)],
            "shipping_address": "广东省广州市 · 松果大学学生宿舍 2 栋 501",
            "shipping_phone": "13800000003",
        },
    ]

    for data in demo_data:
        created_at = now - timedelta(days=data["days_ago"])
        order = Order(
            order_no=data["order_no"],
            user_id=customer.id,
            status=data["status"],
            shipping_name=customer.username,
            shipping_phone=data["shipping_phone"],
            shipping_address=data["shipping_address"],
            created_at=created_at,
            total_amount=Decimal("0.00"),
        )
        total = Decimal("0.00")
        for product_name, quantity in data["items"]:
            product = products[product_name]
            subtotal = product.price * quantity
            total += subtotal
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    product_price=product.price,
                    quantity=quantity,
                    subtotal=subtotal,
                )
            )
        order.total_amount = total

        paid_at = created_at + timedelta(minutes=15)
        shipped_at = created_at + timedelta(days=1)
        completed_at = created_at + timedelta(days=3)

        order.logs.append(
            OrderStatusLog(
                status="pending_payment",
                note="订单已创建，等待付款",
                created_at=created_at,
            )
        )
        order.paid_at = paid_at
        order.logs.append(
            OrderStatusLog(
                status="paid", note="模拟支付成功", created_at=paid_at
            )
        )
        if data["status"] in {"shipped", "completed"}:
            order.shipped_at = shipped_at
            order.logs.append(
                OrderStatusLog(
                    status="shipped", note="管理员确认发货", created_at=shipped_at
                )
            )
        if data["status"] == "completed":
            order.completed_at = completed_at
            order.logs.append(
                OrderStatusLog(
                    status="completed",
                    note="管理员确认订单完成",
                    created_at=completed_at,
                )
            )
        db.session.add(order)


def seed_data():
    """初始化分类、商品、测试账号和演示订单（可重复执行）。"""
    categories = _seed_categories()
    products = _seed_products(categories)
    users = _seed_users()
    _seed_demo_orders(users["customer"], products)
    db.session.commit()
