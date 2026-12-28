"""对已部署站点做一次真实的 HTTP 冒烟测试（顾客下单/支付 + 管理员发货）。

用法：
    python scripts/smoke_remote.py http://你的域名或IP
"""
import re
import sys
import urllib.parse
import urllib.request
from http.cookiejar import CookieJar

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://8.148.247.169").rstrip("/")
CUSTOMER = ("test_customer", "Customer@2027")
ADMIN = ("test_admin", "Admin@2027")


def new_opener():
    jar = CookieJar()
    return urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar))


def get(opener, path):
    with opener.open(BASE + path, timeout=20) as resp:
        return resp.geturl(), resp.read().decode("utf-8", "replace")


def csrf(html):
    m = re.search(r'name="csrf_token" value="([^"]+)"', html)
    if not m:
        raise RuntimeError("页面中没有 csrf_token")
    return m.group(1)


def post(opener, path, data, token=None, extra=None):
    payload = dict(data)
    if token:
        payload["csrf_token"] = token
    if extra:
        payload.update(extra)
    body = urllib.parse.urlencode(payload).encode()
    req = urllib.request.Request(
        BASE + path,
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    with opener.open(req, timeout=25) as resp:
        return resp.geturl(), resp.read().decode("utf-8", "replace")


def login(opener, username, password):
    _, html = get(opener, "/login")
    return post(
        opener,
        "/login",
        {"username": username, "password": password},
        csrf(html),
    )


def main():
    print(f"Testing {BASE}")

    customer = new_opener()
    _, html = login(customer, *CUSTOMER)
    assert "我的订单" in html, "顾客登录失败"
    print("customer login: OK")

    _, html = get(customer, "/products?q=%E8%80%B3%E6%9C%BA")
    assert "云感无线蓝牙耳机" in html, "商品搜索失败"
    m = re.search(r'/product/(\d+)', html)
    assert m, "没有找到商品详情链接"
    product_id = m.group(1)
    _, detail = get(customer, f"/product/{product_id}")
    assert "加入购物车" in detail, "商品详情页异常"
    print(f"product search/detail: OK (product {product_id})")

    _, html = post(
        customer,
        f"/cart/add/{product_id}",
        {"quantity": "1"},
        csrf(detail),
    )
    assert "购物车" in html and "云感无线蓝牙耳机" in html, "加入购物车失败"
    print("add to cart: OK")

    _, checkout_html = get(customer, "/checkout")
    final_url, html = post(
        customer,
        "/checkout",
        {
            "shipping_name": "冒烟测试顾客",
            "shipping_phone": "13800001234",
            "shipping_address": "广东省广州市松果大学实验楼",
        },
        csrf(checkout_html),
    )
    assert "模拟支付" in html, "订单创建/支付页异常"
    m = re.search(r"/orders/(\d+)/pay", final_url)
    order_id = m.group(1) if m else None
    if not order_id:
        # 从订单列表的链接中找最新订单
        _, html = get(customer, "/orders")
        links = re.findall(r"/orders/(\d+)", html)
        if not links:
            raise RuntimeError("没有找到新订单")
        order_id = links[0]
    print(f"checkout: OK (order {order_id})")

    _, pay_html = get(customer, f"/orders/{order_id}/pay")
    _, paid_html = post(customer, f"/orders/{order_id}/pay", {}, csrf(pay_html))
    assert "已付款" in paid_html or "支付成功" in paid_html, "模拟支付失败"
    print("mock payment: OK")

    _, orders_html = get(customer, "/orders")
    assert "订单" in orders_html, "订单历史页异常"
    print("order history: OK")

    admin = new_opener()
    _, html = login(admin, *ADMIN)
    assert "管理后台" in html, "管理员登录失败"
    print("admin login: OK")

    _, dash = get(admin, "/admin")
    assert "总销售额" in dash, "管理后台统计页异常"
    print("admin dashboard: OK")

    _, detail_html = get(admin, f"/admin/orders/{order_id}")
    assert "订单" in detail_html, "管理端订单详情异常"
    _, shipped_html = post(
        admin,
        f"/admin/orders/{order_id}/status",
        {"status": "shipped"},
        csrf(detail_html),
    )
    assert "已发货" in shipped_html, "管理员发货失败"
    print("admin ship: OK")

    _, emails_html = get(admin, "/admin/emails")
    assert "邮件记录" in emails_html, "邮件记录页异常"
    print("email logs page: OK")

    print("ALL REMOTE SMOKE CHECKS PASSED")


if __name__ == "__main__":
    main()
