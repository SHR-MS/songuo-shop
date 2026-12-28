from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1600, 1000
BG = "#f6f2ea"
PAPER = "#fffdf8"
INK = "#1f2b25"
MUTED = "#6f7c73"
GREEN = "#226f56"
GREEN_DARK = "#154a3b"
GREEN_SOFT = "#e7f1eb"
ORANGE = "#d98642"
ORANGE_SOFT = "#fdf0e2"
LINE = "#d9d2c5"

FONT_REGULAR = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def font(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)


img = Image.new("RGB", (W, H), BG)
draw = ImageDraw.Draw(img)

# Title
draw.text((70, 46), "松果小铺 · 系统架构与部署", font=font(52, True), fill=INK)
draw.text(
    (72, 118),
    "Flask + MySQL + Docker Compose · 阿里云轻量应用服务器",
    font=font(25),
    fill=MUTED,
)

# Docker boundary
draw.rounded_rectangle((285, 205, 1215, 850), radius=34, fill=PAPER, outline=GREEN, width=3)
draw.rounded_rectangle((315, 182, 660, 235), radius=26, fill=GREEN)
draw.text((338, 191), "Docker Compose 内部网络", font=font(24, True), fill="#ffffff")


def card(box, fill=PAPER, outline=LINE, radius=24, width=2):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


# Browser
card((42, 360, 250, 610), fill="#fffaf1", outline="#e3d5bb")
draw.text((72, 386), "浏览器 / 校园网", font=font(24, True), fill=INK)
draw.text((72, 438), "顾客端", font=font(21), fill=MUTED)
draw.text((72, 474), "管理员端", font=font(21), fill=MUTED)
draw.text((72, 540), "HTTP :80", font=font(21, True), fill=ORANGE)

# Nginx
card((335, 380, 650, 610), fill="#f5fbf7", outline=GREEN)
draw.text((365, 402), "Nginx 1.27", font=font(30, True), fill=GREEN_DARK)
draw.text((365, 460), "静态文件  /static", font=font(21), fill=INK)
draw.text((365, 500), "反向代理  / → app:8000", font=font(21), fill=INK)
draw.text((365, 552), "端口 80（HTTPS 待备案后配置）", font=font(17), fill=MUTED)

# Flask app
card((700, 265, 1160, 610), fill="#f9f8f1", outline="#d5cbb8")
draw.text((730, 286), "Flask 应用（Gunicorn :8000）", font=font(28, True), fill=INK)

for i, (title, desc) in enumerate(
    [
        ("auth 蓝图", "注册 / 登录 / 注销"),
        ("shop 蓝图", "商品 / 购物车 / 订单 / 模拟支付"),
        ("admin 蓝图", "商品 CRUD / 订单 / 销售统计"),
    ]
):
    top = 345 + i * 84
    card((728, top, 1132, top + 68), fill=GREEN_SOFT, outline="#c9dfd3", radius=16, width=1)
    draw.text((750, top + 14), title, font=font(19, True), fill=GREEN_DARK)
    draw.text((900, top + 16), desc, font=font(17), fill=INK)

draw.text(
    (730, 590),
    "CSRF 校验 · 角色权限 · Jinja2 模板",
    font=font(17),
    fill=MUTED,
)

# MySQL
card((760, 670, 1120, 810), fill="#edf4ff", outline="#c8d8f0")
draw.text((790, 688), "MySQL 8.0", font=font(27, True), fill="#2a4f83")
draw.text(
    (790, 734),
    "users / products / cart_items / orders / …",
    font=font(17),
    fill="#3f5e8a",
)
draw.text((790, 770), "Docker volume: mysql_data", font=font(17), fill="#5f7191")

# SMTP external
card((1260, 380, 1555, 610), fill="#fdf4e8", outline="#efd1ae")
draw.text((1290, 402), "163 / QQ SMTP", font=font(26, True), fill="#8d5a1f")
draw.text((1290, 456), "订单确认邮件", font=font(20), fill=INK)
draw.text((1290, 494), "发货通知邮件", font=font(20), fill=INK)
draw.text((1290, 550), "465 / 587 出站", font=font(18, True), fill=ORANGE)

# Host label
draw.text((72, 880), "阿里云轻量应用服务器 · Ubuntu 22.04 LTS · 2 vCPU / 2 GiB / 40 GiB · 华南 3（广州）", font=font(20), fill=MUTED)
draw.text((72, 925), "课程实验演示系统 · 所有支付为模拟支付", font=font(18), fill="#9a9387")


def arrow(p1, p2, color=GREEN_DARK, width=4, label=None, label_pos=None, both=False):
    import math

    x1, y1 = p1
    x2, y2 = p2
    draw.line((x1, y1, x2, y2), fill=color, width=width)
    angle = math.atan2(y2 - y1, x2 - x1)

    def head(x, y, a):
        size = 16
        # tip at (x,y), triangle points from direction opposite to a
        pts = [
            (x, y),
            (x - size * math.cos(a - 0.45), y - size * math.sin(a - 0.45)),
            (x - size * math.cos(a + 0.45), y - size * math.sin(a + 0.45)),
        ]
        draw.polygon(pts, fill=color)

    head(x2, y2, angle)
    if both:
        head(x1, y1, angle + math.pi)
    if label:
        lx, ly = label_pos or ((x1 + x2) / 2 - 25, (y1 + y2) / 2 - 34)
        draw.text((lx, ly), label, font=font(17, True), fill=color)


arrow((252, 485), (332, 485), label="HTTP :80", label_pos=(258, 444))
arrow((652, 485), (698, 485), label="proxy", label_pos=(652, 444))
arrow((930, 612), (930, 668), label="SQLAlchemy / SQL", label_pos=(946, 626))
arrow((1162, 470), (1258, 470), label="SMTP", label_pos=(1186, 430))

out = Path(__file__).resolve().parent.parent / "docs" / "architecture.png"
img.save(out)
print(f"saved {out}")
