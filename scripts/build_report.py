from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

TEMPLATE = Path(r"C:\Users\m1872\Downloads\实验报告模板.docx")
OUT = Path(__file__).resolve().parent.parent / "docs" / "202430451463_孙浩然.docx"
ARCH_IMAGE = Path(__file__).resolve().parent.parent / "docs" / "architecture.png"
SCREENSHOTS = Path(__file__).resolve().parent.parent / "docs" / "screenshots"

doc = Document(TEMPLATE)


def set_paragraph_text(paragraph, text):
    """保留段首 run 的格式，替换整段文字。"""
    if paragraph.runs:
        paragraph.runs[0].text = text
        for run in list(paragraph.runs)[1:]:
            run._element.getparent().remove(run._element)
    else:
        paragraph.add_run(text)


def format_run(run, size=12, bold=False, italic=False, ascii_font="Calibri", east_asia="宋体", color=None):
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.append(rFonts)
    rFonts.set(qn("w:eastAsia"), east_asia)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def shade_paragraph(paragraph, fill):
    pPr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def shade_cell(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    tcPr.append(shd)


def clear_cell(cell):
    for paragraph in list(cell.paragraphs):
        paragraph._element.getparent().remove(paragraph._element)
    cell.add_paragraph()


def add_para(
    cell,
    text="",
    size=12,
    bold=False,
    italic=False,
    align=WD_ALIGN_PARAGRAPH.LEFT,
    color=None,
    space_before=0,
    space_after=4,
    line_spacing=1.2,
    indent=None,
    shade=None,
    keep_with_next=False,
    ascii_font="Calibri",
    east_asia="宋体",
):
    paragraph = cell.add_paragraph()
    paragraph.alignment = align
    paragraph.paragraph_format.space_before = Pt(space_before)
    paragraph.paragraph_format.space_after = Pt(space_after)
    paragraph.paragraph_format.line_spacing = line_spacing
    if indent is not None:
        paragraph.paragraph_format.left_indent = Inches(indent)
    if keep_with_next:
        paragraph.paragraph_format.keep_with_next = True
    if text:
        run = paragraph.add_run(text)
        format_run(run, size=size, bold=bold, italic=italic, ascii_font=ascii_font, east_asia=east_asia, color=color)
    if shade:
        shade_paragraph(paragraph, shade)
    return paragraph


def add_h1(cell, text):
    return add_para(
        cell,
        text,
        size=15,
        bold=True,
        space_before=10,
        space_after=6,
        keep_with_next=True,
    )


def add_h2(cell, text):
    return add_para(
        cell,
        text,
        size=13,
        bold=True,
        space_before=9,
        space_after=4,
        keep_with_next=True,
    )


def add_bullet(cell, text, size=12):
    return add_para(cell, "• " + text, size=size, indent=0.25, space_after=2)


def add_code(cell, code, size=8.5):
    for line in code.strip("\n").splitlines():
        add_para(
            cell,
            line,
            size=size,
            ascii_font="Consolas",
            east_asia="宋体",
            space_before=0,
            space_after=0,
            line_spacing=1.0,
            indent=0.18,
            shade="F2F4F2",
        )
    add_para(cell, "", size=4, space_after=3)


def add_table_borders(table, color="B7C7BC"):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        element = OxmlElement(f"w:{edge}")
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), color)
        borders.append(element)
    tblPr.append(borders)


def add_data_table(cell, headers, rows, widths, font_size=9.5):
    table = cell.add_table(rows=1, cols=len(headers))
    table.autofit = False
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    add_table_borders(table)

    header_cells = table.rows[0].cells
    for i, header in enumerate(headers):
        header_cell = header_cells[i]
        shade_cell(header_cell, "EAF2EC")
        paragraph = header_cell.paragraphs[0]
        paragraph.paragraph_format.space_after = Pt(1)
        paragraph.paragraph_format.line_spacing = 1.0
        run = paragraph.add_run(header)
        format_run(run, size=font_size, bold=True)

    for row_values in rows:
        row = table.add_row()
        for i, value in enumerate(row_values):
            paragraph = row.cells[i].paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(1)
            paragraph.paragraph_format.line_spacing = 1.0
            run = paragraph.add_run(str(value))
            format_run(run, size=font_size)

    for row in table.rows:
        for i, width in enumerate(widths):
            row.cells[i].width = Inches(width)

    add_para(cell, "", size=4, space_after=2)
    return table


def add_image(cell, path, width=5.2, caption=None):
    paragraph = cell.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.space_before = Pt(6)
    paragraph.paragraph_format.space_after = Pt(2)
    paragraph.paragraph_format.keep_with_next = True
    run = paragraph.add_run()
    run.add_picture(str(path), width=Inches(width))
    if caption:
        add_para(
            cell,
            caption,
            size=9,
            italic=True,
            align=WD_ALIGN_PARAGRAPH.CENTER,
            color="6F7C73",
            space_after=8,
        )


def add_screenshot_placeholder(cell, text):
    paragraph = add_para(
        cell,
        f"【此处插入截图：{text}】",
        size=10,
        italic=True,
        align=WD_ALIGN_PARAGRAPH.CENTER,
        color="7A7A7A",
        space_before=4,
        space_after=8,
        shade="F5F2EA",
    )
    return paragraph


# ---------- 封面 ----------
cover = doc.paragraphs
set_paragraph_text(cover[2], "实验题目： 设计并实现一个在线购物网站（松果小铺）的开发与在线部署")
set_paragraph_text(cover[3], "姓名： 孙浩然                      学号： 202430451463")
set_paragraph_text(cover[4], "班级： 24网工")
set_paragraph_text(cover[5], "提交日期：       2027-01-13")
set_paragraph_text(cover[6], "代码托管地址： https://github.com/SHR-MS/songuo-shop")
set_paragraph_text(cover[7], "部署在线网站： http://8.148.247.169/")
set_paragraph_text(
    cover[8],
    "测试账号口令： 顾客 test_customer / Customer@2027；管理员 test_admin / Admin@2027",
)

# ---------- 实验概述 ----------
table = doc.tables[0]
overview_cell = table.rows[1].cells[0]

# 补充项目名称与实现概述（原模板中标题后的空段落）
set_paragraph_text(
    overview_cell.paragraphs[2],
    "本项目实现为“松果小铺”在线购物网站，使用 Flask + MySQL 完成后端业务，使用 Nginx + Gunicorn 部署，"
    "通过 Docker Compose 在阿里云轻量应用服务器上运行。系统支持模拟支付与真实 SMTP 邮件通知，"
    "并提供商品、订单、客户与销售统计管理后台。",
)
format_run(overview_cell.paragraphs[2].runs[0], size=12)

env_lines = [
    "操作系统：Windows（开发机）、Ubuntu 22.04.5 LTS（阿里云服务器）",
    "开发语言与框架：Python 3.12、Flask 3.1、Jinja2、Flask-Login、Flask-SQLAlchemy、Flask-Mail",
    "数据库：MySQL 8.0（Docker 容器，数据卷持久化）",
    "部署工具：Docker Engine 29.10.2、Docker Compose v5.8.1、Nginx 1.27、Gunicorn 23",
    "云服务器：阿里云轻量应用服务器，2 vCPU / 2 GiB 内存 / 40 GiB 系统盘，华南 3（广州）",
    "开发与测试工具：Visual Studio Code、Git、pytest 8.3.4、163 邮箱 SMTP、浏览器",
]
for index, line in enumerate(env_lines):
    paragraph = overview_cell.paragraphs[15 + index] if index < 3 else overview_cell.add_paragraph()
    paragraph.paragraph_format.space_after = Pt(2)
    run = paragraph.add_run(line)
    format_run(run, size=12)

# 在“基本功能要求”后补充目前实现情况
add_para(
    overview_cell,
    "实现情况：上述顾客端、销售管理端以及客户管理、浏览/购买日志功能均已实现；"
    "付款为课程实验模拟支付，邮件通过 163 邮箱 SMTP 实际发送。",
    size=12,
    space_before=6,
    space_after=4,
)

# ---------- 实验内容 ----------
content_cell = table.rows[2].cells[0]
clear_cell(content_cell)

add_h1(content_cell, "实验内容")

add_h2(content_cell, "一、系统设计")
add_para(
    content_cell,
    "系统采用单体 Web 应用架构。浏览器通过 Nginx 访问网站，Nginx 将静态文件和 /static 请求直接返回，"
    "其余请求反向代理到 Gunicorn 中的 Flask 应用；Flask 通过 SQLAlchemy 访问 MySQL，"
    "并通过 SMTP 发送订单邮件。三个服务由 Docker Compose 编排，运行在同一台云服务器上。",
)
add_image(content_cell, ARCH_IMAGE, width=5.3, caption="图 1 松果小铺系统架构与部署图")
add_para(
    content_cell,
    "功能模块划分如下：",
    space_before=2,
    space_after=2,
)
add_bullet(content_cell, "顾客端：注册、登录、注销；商品列表、分类筛选、关键词搜索、商品详情；购物车与数量修改；结算与收货信息；模拟支付；订单历史、订单状态和状态时间线；取消待付款订单。")
add_bullet(content_cell, "管理端：商品目录添加/修改/删除；订单列表与按状态筛选；确认发货/完成/取消；销售统计报表；客户管理与客户浏览/购买日志；邮件发送记录。")
add_bullet(content_cell, "公共能力：密码哈希存储、Flask-Login 登录态、角色权限校验、CSRF 校验、订单商品快照、订单状态日志、数据库持久化与 Docker 部署。")

add_h2(content_cell, "数据库设计")
add_para(
    content_cell,
    "数据库采用 MySQL 8.0，共设计 9 张表，主要表结构如下：",
    space_after=4,
)
add_data_table(
    content_cell,
    ["表名", "用途", "关键字段"],
    [
        ["users", "顾客与管理员账号", "username、email、password_hash、role"],
        ["categories", "商品分类", "name"],
        ["products", "商品信息", "name、price、stock、category_id、is_active"],
        ["cart_items", "购物车", "user_id、product_id、quantity"],
        ["orders", "订单主表", "order_no、user_id、total_amount、status、收货信息、支付/发货时间"],
        ["order_items", "订单明细", "product_name、product_price、quantity、subtotal"],
        ["order_status_logs", "订单状态流转记录", "order_id、status、note、created_at"],
        ["product_views", "顾客浏览日志", "user_id、product_id、product_name、viewed_at"],
        ["email_logs", "邮件发送记录", "order_id、recipient、subject、status、error"],
    ],
    widths=[1.0, 1.75, 2.55],
    font_size=9,
)
add_para(
    content_cell,
    "其中 order_items 保存商品名称与价格快照，即使管理员删除商品，历史订单仍可显示；"
    "product_views 保存浏览时的商品名称快照，用于管理员的客户浏览日志页面。"
    "订单与订单明细、订单状态日志之间的关联，以及用户与购物车、订单的关联，"
    "均在 SQLAlchemy 模型中定义。",
)

add_h2(content_cell, "安全设计")
add_bullet(content_cell, "密码使用 Werkzeug 的 generate_password_hash / check_password_hash 保存和校验，不保存明文。")
add_bullet(content_cell, "管理员路由统一检查当前用户 role == 'admin'；未登录访问受保护页面跳转登录页，普通顾客访问后台返回 403。")
add_bullet(content_cell, "所有 POST 表单带 CSRF Token，在应用 before_request 中校验；使用 SQLAlchemy 查询避免 SQL 拼接；Jinja2 默认转义输出。")
add_bullet(content_cell, "数据库不暴露公网，只能通过 Docker 内部网络访问；密钥、数据库密码和邮箱授权码保存在服务器 .env 文件中，不提交到代码仓库。")

add_h2(content_cell, "二、代码实现")
add_para(
    content_cell,
    "项目采用 Flask 蓝图划分 auth（认证）、shop（商城主流程）和 admin（管理后台）三个模块。"
    "数据模型定义在 app/models.py，订单邮件逻辑在 app/email_utils.py，初始化数据在 app/seed.py。"
    "主要源码文件说明已写入 README.md。下面给出部分关键代码（含注释）。",
)
add_para(content_cell, "关键文件与职责：", bold=True, space_before=4, space_after=2)
add_bullet(content_cell, "app/auth.py：注册、登录、注销，检查用户名/邮箱唯一性，登录后按角色跳转。")
add_bullet(content_cell, "app/shop.py：商品列表/详情、浏览日志、购物车、结算、模拟支付、订单历史/取消。")
add_bullet(content_cell, "app/admin.py：销售统计、商品 CRUD、订单管理、客户管理、客户浏览/购买日志、邮件记录。")
add_bullet(content_cell, "app/email_utils.py：组装支付成功/已发货邮件，记录 EmailLog 状态并发送。")
add_bullet(content_cell, "app/__init__.py：应用工厂、配置、CSRF、登录管理、错误页和模板过滤器。")

add_para(content_cell, "（1）用户密码与角色模型：", bold=True, space_before=4, space_after=1)
add_code(
    content_cell,
    '''class User(UserMixin, db.Model):
    __tablename__ = "users"
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="customer")

    def set_password(self, password):          # 注册时保存密码哈希
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):        # 登录时校验密码
        return check_password_hash(self.password_hash, password)''',
)

add_para(content_cell, "（2）结算时创建订单并保存商品快照：", bold=True, space_before=4, space_after=1)
add_code(
    content_cell,
    '''# 创建订单，并将购物车商品转为订单明细快照
order = Order(order_no=generate_order_no(), user_id=current_user.id,
              total_amount=total, status="pending_payment",
              shipping_name=shipping_name, shipping_phone=shipping_phone,
              shipping_address=shipping_address)
db.session.add(order)
db.session.flush()
for item in items:
    order.items.append(OrderItem(
        product_id=item.product_id, product_name=item.product.name,
        product_price=item.product.price, quantity=item.quantity,
        subtotal=item.subtotal))
order.logs.append(OrderStatusLog(status="pending_payment", note="订单已创建，等待付款"))
for item in items:
    db.session.delete(item)                    # 清空购物车
db.session.commit()''',
)

add_para(content_cell, "（3）模拟支付并发送确认邮件：", bold=True, space_before=4, space_after=1)
add_code(
    content_cell,
    '''# 支付成功后扣减库存、更新状态并记录状态日志
for item in order.items:
    item.product.stock -= item.quantity
order.status = "paid"
order.paid_at = datetime.now()
order.logs.append(OrderStatusLog(status="paid", note="模拟支付成功"))
db.session.commit()

# 支付确认邮件；函数内部会记录 EmailLog 并捕获 SMTP 异常
email_status, email_error = send_order_email(order, "paid")''',
)

add_para(content_cell, "（4）顾客浏览日志与管理员客户查询：", bold=True, space_before=4, space_after=1)
add_code(
    content_cell,
    '''# 登录顾客查看商品详情时记录浏览日志供后台查询
if current_user.is_authenticated:
    db.session.add(ProductView(
        user_id=current_user.id,
        product_id=product.id,
        product_name=product.name))
    db.session.commit()

# 管理员客户管理：按顾客汇总订单数、消费金额和浏览记录
order_counts = dict(db.session.query(Order.user_id, func.count(Order.id))
                    .group_by(Order.user_id).all())
view_counts = dict(db.session.query(ProductView.user_id, func.count(ProductView.id))
                   .group_by(ProductView.user_id).all())''',
)

add_para(
    content_cell,
    "代码托管地址：https://github.com/SHR-MS/songuo-shop 。仓库中的 README.md 已注明学号、姓名和源代码文件说明。",
    bold=True,
    space_before=6,
    space_after=4,
)

add_h2(content_cell, "三、功能测试")
add_para(
    content_cell,
    "测试分为两部分：一是本地 pytest 自动化测试，使用 Flask test client 和临时 SQLite 测试库，"
    "覆盖认证、购物车、订单、支付、邮件记录、管理员 CRUD、客户日志、权限和 CSRF；"
    "二是在阿里云线上环境进行真实 HTTP 冒烟测试，使用 MySQL 数据库完成下单、模拟支付、"
    "管理员发货和 163 邮箱实际发信。",
)
add_para(
    content_cell,
    "自动化测试执行 pytest -q，结果为 9 passed；线上冒烟测试依次验证顾客登录、商品查询、"
    "加入购物车、结算、模拟支付、订单历史、管理员登录、发货和邮件记录，全部通过。"
    "测试账号：顾客 test_customer / Customer@2027，管理员 test_admin / Admin@2027。",
)
add_data_table(
    content_cell,
    ["编号", "测试内容", "结果"],
    [
        ["TC01", "首页、商品列表、搜索、商品详情、404 页面", "通过"],
        ["TC02", "注册、登录、注销，未登录跳转", "通过"],
        ["TC03", "购物车添加、结算、创建待付款订单", "通过"],
        ["TC04", "模拟支付，订单变为已付款、库存扣减", "通过"],
        ["TC05", "支付后生成邮件记录并真实发送", "通过"],
        ["TC06", "订单历史、状态时间线、取消待付款订单", "通过"],
        ["TC07", "管理员商品添加、修改、删除", "通过"],
        ["TC08", "管理员订单筛选、发货、完成，发货邮件", "通过"],
        ["TC09", "销售统计报表、管理员邮件记录", "通过"],
        ["TC10", "客户管理、客户浏览/购买日志", "通过"],
        ["TC11", "普通顾客访问后台 403、缺少 CSRF 的 POST 返回 400", "通过"],
    ],
    widths=[0.55, 3.65, 1.1],
    font_size=9.5,
)
screenshots_heading = add_para(content_cell, "部分功能测试截图：", bold=True, space_before=4)
screenshots_heading.paragraph_format.page_break_before = True
for file_name, caption in [
    ("01_home.png", "图 2 网站首页"),
    ("03_search.png", "图 3 商品搜索"),
    ("04_product_detail.png", "图 4 商品详情"),
    ("05_cart.png", "图 5 购物车"),
    ("06_checkout.png", "图 6 确认订单"),
    ("07_pay.png", "图 7 模拟支付"),
    ("09_order_detail.png", "图 8 订单详情与状态时间线"),
    ("10_admin_dashboard.png", "图 9 管理后台与销售统计"),
    ("11_admin_products.png", "图 10 商品管理"),
    ("13_admin_orders.png", "图 11 订单管理"),
    ("16_admin_customer_detail.png", "图 12 客户管理与浏览/购买日志"),
    ("17_admin_emails.png", "图 13 管理员邮件记录"),
]:
    add_image(content_cell, SCREENSHOTS / file_name, width=4.4, caption=caption)
add_para(
    content_cell,
    "邮件发送结果为真实发送：订单 5 和订单 6 的支付成功/发货邮件均已通过 163 邮箱 SMTP 发出，"
    "管理员后台邮件记录中状态均为“已发送”（见图 13）。",
    size=10.5,
    space_before=3,
)

add_h2(content_cell, "四、应用部署")
add_para(content_cell, "服务器与运行环境：阿里云轻量应用服务器，2 核 2 GiB 内存、40 GiB 系统盘，"
                      "地域为华南 3（广州），公网 IP 为 8.148.247.169；操作系统 Ubuntu 22.04.5 LTS。")
add_para(content_cell, "部署步骤：", bold=True, space_before=4, space_after=2)
steps = [
    "购买阿里云轻量应用服务器并安装 Ubuntu，设置安全组/防火墙只放行 22、80、443 端口。",
    "安装 Docker Engine 与 Docker Compose 插件；由于 Docker Hub 在国内访问不稳定，配置了可用的 registry mirror。",
    "将项目上传到 /opt/songuo-shop，复制 .env.example 为 .env，填写随机 SECRET_KEY、MySQL 密码和 163 邮箱 SMTP 授权码。",
    "执行 docker compose up -d --build，首次启动时由 init_db.py 等待 MySQL 健康后建表，并写入商品、测试账号和演示订单。",
    "使用浏览器访问公网 IP 检查首页、商品、购物车、结算、模拟支付、订单、后台统计和邮件记录。",
    "本实验使用公网 IP 即可访问，不需要强制购买域名；如后续需要域名，再购买域名完成实名、ICP 备案、DNS 解析并配置 HTTPS。",
    "将 .env、数据库和 Docker volume 保留在服务器上，定期备份数据库并保持网站运行，满足报告提交后 3 个月的在线要求。",
]
for i, step in enumerate(steps, 1):
    add_para(content_cell, f"{i}. {step}", indent=0.0, space_after=2)
add_para(
    content_cell,
    "当前在线地址：http://8.148.247.169/；测试账号：顾客 test_customer / Customer@2027，"
    "管理员 test_admin / Admin@2027。",
    bold=True,
    space_before=5,
)
add_para(content_cell, "部署截图与运行状态：", bold=True, space_before=3, space_after=2)
add_image(content_cell, SCREENSHOTS / "20_server_instance.png", width=4.4, caption="图 14 阿里云服务器实例运行状态")
add_image(content_cell, SCREENSHOTS / "21_firewall.png", width=4.6, caption="图 15 服务器防火墙放行 22/80/443")
add_para(content_cell, "docker compose ps 实际输出：", size=10.5, space_before=3, space_after=2)
add_code(
    content_cell,
    '''songuo-shop-app-1  songuo-shop-app   Up 19 minutes          8000/tcp
songuo-shop-db-1   mysql:8.0         Up 36 minutes (healthy) 3306/tcp, 33060/tcp
songuo-shop-web-1  nginx:1.27-alpine Up 36 minutes          0.0.0.0:80->80/tcp, [::]:80->80/tcp''',
    size=8,
)

add_h2(content_cell, "五、参考文献")
for i, ref in enumerate(
    [
        "Flask Documentation. https://flask.palletsprojects.com/",
        "Flask-SQLAlchemy Documentation. https://flask-sqlalchemy.palletsprojects.com/",
        "SQLAlchemy Documentation. https://docs.sqlalchemy.org/",
        "MySQL 8.0 Reference Manual. https://dev.mysql.com/doc/refman/8.0/en/",
        "Docker Documentation. https://docs.docker.com/",
        "Nginx Documentation. https://nginx.org/en/docs/",
        "pytest Documentation. https://docs.pytest.org/",
        "课程实验说明：ex.html（网络应用架构设计与开发 课程实验）",
    ],
    1,
):
    add_para(content_cell, f"[{i}] {ref}", size=10.5, space_after=1)

# ---------- 小结 / AI 辅助心得体会 ----------
reflection_cell = table.rows[4].cells[0]
clear_cell(reflection_cell)
add_para(
    reflection_cell,
    "本次实验完成了在线购物网站的完整开发与部署，包括顾客购物流程、管理后台、邮件通知和客户浏览日志。"
    "下面重点总结使用 AI 辅助完成本课程实验的心得体会。",
    size=12,
    space_after=6,
)
for paragraph in [
    "（1）提示词的使用方式。开始时我先将实验说明 ex.html 和基本功能要求提供给 AI，让它按顾客端、管理端、部署三部分拆解任务，并先给出实现方案而不是直接堆代码。每轮只确认一个关键决策（技术栈选 Flask、数据库使用 MySQL、部署使用 Docker Compose），再分模块实现。遇到 Docker、MySQL 或邮件配置问题时，我把终端报错、服务器截图和命令结果反馈给 AI，让它先分析原因，再给出下一步；同时要求它提供测试用例和验证方法，执行后再把结果反馈。",
    "（2）效率提升。AI 帮助生成了 Flask 蓝图、数据模型、Jinja2 模板、CSS 样式、Docker Compose、Nginx 配置和 pytest 测试，节省了大量查文档和写样板代码的时间。在 Docker Hub 访问、构建镜像、配置 163 SMTP 和排查容器状态时，AI 提供的排查思路减少了试错。原本需要较长时间的部署流程，较快地实现了可用版本。",
    "（3）自身能力的提升。通过这次实验，我对 Flask 请求生命周期、Flask-Login 登录态、SQLAlchemy 关系映射、CSRF、MySQL 事务、Docker Compose、Nginx 反向代理、SMTP 发信和 ICP 备案流程有了更具体的理解。AI 代码不是直接照抄，而是结合测试结果、数据库数据和页面效果逐步修改，因此我也对自己能讲清楚的部分进行了复盘。",
    "（4）局限性与注意事项。AI 无法代替我操作阿里云控制台等需要本人完成身份验证的步骤；它有时会基于假设给出命令，必须以实际报错、日志和测试结果为准。服务器 root 密码、数据库密码、邮箱授权码等敏感信息不能随意公开或交给 AI 长期保存。生成的代码也需要审查，不能因为能运行就忽略安全性和可维护性。",
    "（5）未来展望。后续可以把 AI 作为“结对编程”助手，用于需求拆解、代码审查、测试用例设计和文档整理；但方案选择、安全配置、部署验证仍要由自己负责。AI 能提升效率，但不能替代基础知识和独立思考；希望未来在更复杂的项目中把 AI 的效率优势与自己的工程判断结合起来。",
]:
    add_para(reflection_cell, paragraph, size=12, space_after=5)

# 清理单元格开头多余的空段落
for cell in (content_cell, reflection_cell):
    if cell.paragraphs and not cell.paragraphs[0].text.strip() and len(cell.paragraphs) > 1:
        first = cell.paragraphs[0]
        first._element.getparent().remove(first._element)

# 让教师评语部分单独起页，并尽量避免评语单元格跨页拆开
table.rows[5].cells[0].paragraphs[0].paragraph_format.page_break_before = True
for row_index in (5, 6):
    trPr = table.rows[row_index]._tr.get_or_add_trPr()
    if trPr.find(qn("w:cantSplit")) is None:
        trPr.append(OxmlElement("w:cantSplit"))

# ---------- 保存 ----------
OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(f"saved: {OUT}")
