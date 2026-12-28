"""用本机 Edge + Playwright 抓取部署站点页面截图，供实验报告使用。"""

import os
import re
from pathlib import Path

from playwright.sync_api import sync_playwright

BASE = "http://8.148.247.169"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "screenshots"
OUT.mkdir(parents=True, exist_ok=True)

CUSTOMER = ("test_customer", "Customer@2027")
ADMIN = ("test_admin", "Admin@2027")


def shot(page, name, full_page=True):
    path = OUT / name
    page.screenshot(path=str(path), full_page=full_page)
    print("saved", path)


def login(page, credentials):
    page.goto(BASE + "/login", wait_until="networkidle")
    page.locator('input[name="username"]').fill(credentials[0])
    page.locator('input[name="password"]').fill(credentials[1])
    page.locator('form.form-stack button[type="submit"]').click()
    page.wait_for_load_state("networkidle")


with sync_playwright() as p:
    browser = p.chromium.launch(channel="msedge", headless=True)

    # 公共页面
    public = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="zh-CN")
    page = public.new_page()
    page.goto(BASE + "/", wait_until="networkidle")
    shot(page, "01_home.png")
    page.goto(BASE + "/products", wait_until="networkidle")
    shot(page, "02_products.png")
    page.goto(BASE + "/products?q=%E8%80%B3%E6%9C%BA", wait_until="networkidle")
    shot(page, "03_search.png")
    page.goto(BASE + "/product/1", wait_until="networkidle")
    shot(page, "04_product_detail.png")
    public.close()

    # 顾客流程
    customer = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="zh-CN")
    cpage = customer.new_page()
    login(cpage, CUSTOMER)
    cpage.goto(BASE + "/product/1", wait_until="networkidle")
    cpage.locator('button[type="submit"]', has_text="加入购物车").click()
    cpage.wait_for_load_state("networkidle")
    shot(cpage, "05_cart.png")
    cpage.goto(BASE + "/checkout", wait_until="networkidle")
    shot(cpage, "06_checkout.png")
    cpage.locator('input[name="shipping_name"]').fill("测试顾客")
    cpage.locator('input[name="shipping_phone"]').fill("13800001234")
    cpage.locator('textarea[name="shipping_address"]').fill("广东省广州市松果大学实验楼")
    cpage.locator('button[type="submit"]', has_text="提交订单").click()
    cpage.wait_for_load_state("networkidle")
    pay_url = cpage.url
    print("pay url:", pay_url)
    shot(cpage, "07_pay.png")
    order_id = re.search(r"/orders/(\d+)/pay", pay_url).group(1)

    # 取消刚创建的待付款订单，避免留下测试待付款订单
    cpage.locator('button', has_text="取消订单").click()
    cpage.wait_for_load_state("networkidle")

    cpage.goto(BASE + "/orders", wait_until="networkidle")
    shot(cpage, "08_orders.png")
    cpage.goto(BASE + "/orders/6", wait_until="networkidle")
    shot(cpage, "09_order_detail.png")
    customer.close()

    # 管理员后台
    admin = browser.new_context(viewport={"width": 1440, "height": 1000}, locale="zh-CN")
    apage = admin.new_page()
    login(apage, ADMIN)
    apage.goto(BASE + "/admin", wait_until="networkidle")
    shot(apage, "10_admin_dashboard.png")
    apage.goto(BASE + "/admin/products", wait_until="networkidle")
    shot(apage, "11_admin_products.png")
    apage.goto(BASE + "/admin/products/1/edit", wait_until="networkidle")
    shot(apage, "12_admin_product_edit.png")
    apage.goto(BASE + "/admin/orders", wait_until="networkidle")
    shot(apage, "13_admin_orders.png")
    apage.goto(BASE + "/admin/orders/6", wait_until="networkidle")
    shot(apage, "14_admin_order_detail.png")
    apage.goto(BASE + "/admin/customers", wait_until="networkidle")
    shot(apage, "15_admin_customers.png")
    apage.goto(BASE + "/admin/customers/1", wait_until="networkidle")
    shot(apage, "16_admin_customer_detail.png")
    apage.goto(BASE + "/admin/emails", wait_until="networkidle")
    shot(apage, "17_admin_emails.png")
    admin.close()

    browser.close()

print("created test pending order and cancelled it; order id:", order_id)
