# 松果小铺 · 网络应用架构设计与开发课程实验

> 一个基于 Flask + MySQL 的在线购物网站，包含顾客侧购物流程、邮件通知和管理员后台。

- **学号**：`202430451463`
- **姓名**：`孙浩然`
- **班级**：`24网工`
- **在线地址**：`http://8.148.247.169/`
- **代码仓库**：`https://github.com/SHR-MS/songuo-shop`
- **实验报告**：`docs/202430451463_孙浩然.docx`（另有同名 PDF 版本）

---

## 一、项目简介

“松果小铺”是一个面向课程实验的在线购物网站，选用数码、服饰、家居、食品、文具等生活类商品作为演示数据。

项目完整实现了实验要求中的基本功能：

**顾客侧**

- 顾客注册、登录、注销
- 商品列表、分类浏览、关键词搜索、商品详情
- 加入购物车、修改数量、移除商品
- 结算时填写收货信息，创建订单
- 模拟支付（不调用真实支付接口）
- 支付成功后发送订单确认邮件
- 查看订单状态与历史订单
- 查看订单状态流转记录、取消待付款订单

**销售管理侧**

- 商品目录管理：添加、修改、删除商品
- 商品搜索、上架/下架状态管理
- 订单管理：查看订单详情，按状态筛选
- 订单状态流转：待付款 → 已付款 → 已发货 → 已完成
- 发货时自动发送发货邮件
- 销售统计报表：总销售额、销售订单数、平均客单价、近 7 日销售额、热销商品、订单状态分布
- 客户管理：查看顾客列表、订单数、消费金额、浏览记录
- 客户浏览/购买日志：登录顾客浏览商品时自动记录，购买日志体现为订单历史
- 邮件记录查询：可排查 SMTP 是否真正发送成功

**其他**

- 密码使用 Werkzeug 哈希存储
- 登录会话、管理员权限校验
- 表单 CSRF 校验
- 商品价格与名称在订单中做快照，删除商品不会破坏历史订单
- 测试账号、演示商品、演示订单在首次初始化时自动生成
- 不依赖外部 CDN，样式和图片全部本地提供

---

## 二、技术方案

| 类别 | 选型 | 说明 |
| --- | --- | --- |
| 后端 | Python 3.12 + Flask 3.1 | 轻量 Web 框架，便于完成课程实验 |
| ORM | Flask-SQLAlchemy / SQLAlchemy | 数据模型与 MySQL 访问 |
| 数据库 | MySQL 8.0 | 生产环境使用 Docker 中的 MySQL |
| 登录态 | Flask-Login | 顾客与管理员共用登录入口，按角色区分权限 |
| 邮件 | Flask-Mail + QQ/163 SMTP | 支付成功、发货时发送邮件 |
| 模板 | Jinja2 | 服务端渲染页面 |
| 前端 | 原生 HTML/CSS + 少量原生 JS 无关逻辑 | 无外部 CDN，校园网访问不依赖第三方资源 |
| 部署 | Docker + Docker Compose + Nginx + Gunicorn | Nginx 反向代理并托管静态文件 |
| 测试 | pytest + Flask test client | 覆盖顾客购物流程、邮件记录、管理员 CRUD、权限与 CSRF |

### 整体架构

![系统架构图](docs/architecture.png)

```text
                     ┌─────────────────────────────┐
  浏览器 / 校园网 ───▶│ Nginx :80                   │
                     │  /static → 静态文件         │
                     │  / → 反向代理到 app:8000    │
                     └──────────────┬──────────────┘
                                    │
                     ┌──────────────▼──────────────┐
                     │ Gunicorn + Flask            │
                     │  auth / shop / admin 蓝图   │
                     └───────┬─────────────┬───────┘
                             │             │
                     ┌───────▼───────┐ ┌───▼──────────────┐
                     │ MySQL 8.0     │ │ QQ/163 SMTP 邮件  │
                     │ (Docker 卷)   │ │ (支付/发货通知)   │
                     └───────────────┘ └──────────────────┘
```

### 主要数据表

| 表 | 说明 |
| --- | --- |
| `users` | 用户：用户名、邮箱、密码哈希、角色（customer/admin） |
| `categories` | 商品分类 |
| `products` | 商品：名称、描述、价格、库存、图片、分类、上架状态 |
| `cart_items` | 购物车项：用户、商品、数量（用户+商品唯一） |
| `orders` | 订单：订单号、顾客、总额、状态、收货信息、支付/发货/完成时间 |
| `order_items` | 订单明细：商品名称/价格快照、数量、小计 |
| `order_status_logs` | 订单状态流转记录 |
| `product_views` | 顾客浏览日志：用户、商品、商品名称快照、浏览时间 |
| `email_logs` | 邮件发送记录：收件人、主题、正文、发送状态、错误信息 |

---

## 三、目录结构与源码说明

```text
online-shop/
├── app/
│   ├── __init__.py          # Flask 应用工厂、配置、CSRF、模板过滤器、错误页、CLI
│   ├── extensions.py        # db / login_manager / mail 扩展对象
│   ├── constants.py         # 订单状态、状态流转、邮件状态等常量
│   ├── models.py            # 用户、分类、商品、购物车、订单、明细、状态日志、浏览日志、邮件日志
│   ├── auth.py              # 注册、登录、注销
│   ├── shop.py              # 首页、商品、浏览日志、购物车、结算、模拟支付、订单历史
│   ├── admin.py             # 管理后台：统计、商品 CRUD、订单管理、客户管理、邮件记录
│   ├── email_utils.py       # 订单邮件组装、发送与记录
│   ├── seed.py              # 分类、商品、测试账号、演示订单初始化
│   ├── utils.py             # 安全跳转判断、订单号生成
│   ├── templates/           # Jinja2 页面模板
│   ├── static/css/style.css # 全站样式（本地样式，无 CDN）
│   └── static/img/          # 本地商品 SVG 图片
├── nginx/default.conf       # Nginx 配置
├── tests/test_flow.py       # 自动化测试
├── scripts/generate_product_images.py # 生成商品占位图的脚本
├── Dockerfile               # 应用镜像
├── docker-compose.yml       # MySQL + Flask 应用 + Nginx
├── init_db.py               # 等待 MySQL 并初始化表、种子数据
├── wsgi.py                  # Gunicorn 入口
├── requirements.txt         # 运行依赖
├── requirements-dev.txt     # 测试依赖
├── .env.example             # 环境变量示例
└── README.md
```

---

## 四、本地运行

### 1. 创建虚拟环境并安装依赖

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. 准备环境变量

```bash
cp .env.example .env
```

本地开发时可以不配置邮件；不配置时邮件只记录、不真正发送。默认数据库是 `instance/shop.db`（SQLite），方便本地调试。

如需本地使用 MySQL，设置：

```bash
DATABASE_URL=mysql+pymysql://用户名:密码@127.0.0.1:3306/shopdb?charset=utf8mb4
```

### 3. 初始化数据库

```bash
flask --app wsgi init-db
```

或者：

```bash
python init_db.py
```

### 4. 启动

```bash
flask --app wsgi run --debug
```

浏览器打开 `http://127.0.0.1:5000`。

---

## 五、测试账号与演示数据

首次初始化数据库时自动创建以下账号（可通过 `.env` 修改邮箱和密码）：

| 角色 | 用户名 | 邮箱（默认） | 密码 |
| --- | --- | --- | --- |
| 顾客 | `test_customer` | `test_customer@example.com` | `Customer@2027` |
| 管理员 | `test_admin` | `test_admin@example.com` | `Admin@2027` |

演示数据：

- 5 个商品分类、12 件商品
- 3 笔演示订单（1 笔已完成、1 笔已发货、1 笔已付款）
- 演示订单属于 `test_customer`，登录后可在“我的订单”中看到

> 如果 `.env` 里的测试账号邮箱改成你自己的 QQ 邮箱，首次初始化时生效。若已经初始化过数据库，再改 `TEST_CUSTOMER_EMAIL` 不会自动更新已有账号；可以注册一个新账号，或使用 `MAIL_TO_OVERRIDE`。

---

## 六、邮件配置（QQ 邮箱 / 163 邮箱）

实验要求“付款后发送电子邮件确认发货”。项目在以下两个时机会发邮件：

1. 顾客完成模拟支付：发送“支付成功”订单确认邮件；
2. 管理员将订单标记为“已发货”：发送“已发货”邮件。

### QQ 邮箱配置步骤

1. 登录 QQ 邮箱网页版，进入“设置 → 账号”；
2. 找到“POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV服务”；
3. 开启 **POP3/SMTP 服务** 或 **IMAP/SMTP 服务**；
4. 按提示生成 **授权码**（不是 QQ 登录密码）；
5. 修改服务器上的 `.env`：

```env
MAIL_SERVER=smtp.qq.com
MAIL_PORT=465
MAIL_USE_SSL=true
MAIL_USE_TLS=false
MAIL_USERNAME=你的QQ邮箱@qq.com
MAIL_PASSWORD=你的SMTP授权码
MAIL_DEFAULT_SENDER=你的QQ邮箱@qq.com
```

6. 重建应用容器：

```bash
docker compose up -d --build app
```

7. 登录顾客账号，完成一笔订单支付，再登录管理员后台“邮件记录”查看结果。

### 163 邮箱配置

163 邮箱同样支持 SMTP，推荐使用 465 端口：

```env
MAIL_SERVER=smtp.163.com
MAIL_PORT=465
MAIL_USE_SSL=true
MAIL_USE_TLS=false
MAIL_USERNAME=你的邮箱@163.com
MAIL_PASSWORD=163邮箱SMTP授权码
MAIL_DEFAULT_SENDER=你的邮箱@163.com
```

在 163 邮箱网页版“设置 → POP3/SMTP/IMAP”中开启服务并生成客户端授权密码。如果 465 不通，可尝试 994 端口（SSL）；阿里云一般限制 25 端口出站。

### 说明

- 465 端口使用 SSL：`MAIL_USE_SSL=true`、`MAIL_USE_TLS=false`；
- 587 端口使用 STARTTLS：`MAIL_USE_SSL=false`、`MAIL_USE_TLS=true`；
- 阿里云一般限制出站 25 端口，建议使用 465 或 587；
- 如果暂时不想把邮件发到真实顾客邮箱，可以设置：

```env
MAIL_TO_OVERRIDE=你的QQ邮箱@qq.com
```

这样所有订单邮件都会统一转发到这个地址，邮件正文会注明原始收件人，便于课程演示和截图。

- 未配置 `MAIL_SERVER` 时，邮件不会真正发送，但会在后台“邮件记录”中记录为“未发送（未配置SMTP）”。

---

## 七、Docker 部署

### 1. 服务器准备

- 已在阿里云轻量应用服务器安装 Docker Engine 和 Docker Compose 插件；
- 安全组 / 防火墙已放行 `22`、`80`、`443`；
- 服务器系统：Ubuntu 22.04 LTS；
- 项目目录建议：`/opt/songuo-shop`。

如果 Docker Hub 拉取镜像超时，需要在 `/etc/docker/daemon.json` 配置镜像加速器，然后重启 Docker。本项目服务器已配置可用的镜像源。

检查 Docker：

```bash
docker --version
docker compose version
```

### 2. 上传或拉取项目

```bash
cd /opt
git clone <你的仓库地址> songuo-shop
cd songuo-shop
```

或者把项目压缩包上传后解压到 `/opt/songuo-shop`。

### 3. 配置环境变量

```bash
cp .env.example .env
nano .env
```

必改项：

```env
SECRET_KEY=一段足够长的随机字符串
MYSQL_DATABASE=shopdb
MYSQL_USER=shopuser
MYSQL_PASSWORD=数据库密码（建议纯字母数字）
MYSQL_ROOT_PASSWORD=root密码（建议纯字母数字）
```

邮件配置见第六节。测试账号邮箱可按需修改。

### 4. 启动

```bash
docker compose up -d --build
```

首次启动会：

1. 拉取 MySQL、Python、Nginx 镜像；
2. 构建应用镜像；
3. 等待 MySQL 健康检查通过；
4. 执行 `init_db.py` 建表并写入测试账号、商品、演示订单；
5. 启动 Gunicorn 和 Nginx。

查看状态：

```bash
docker compose ps
docker compose logs -f app
```

服务器本机检查：

```bash
curl http://127.0.0.1/healthz
curl -I http://127.0.0.1/
```

浏览器访问 `http://服务器公网IP`。

### 5. 更新代码

```bash
git pull
docker compose up -d --build
```

如果数据库结构有变化，需要执行迁移；课程项目当前使用 `db.create_all()`，适合本项目。

### 6. 数据库备份

```bash
docker compose exec -T db sh -c 'mysqldump -u"$MYSQL_USER" -p"$MYSQL_PASSWORD" "$MYSQL_DATABASE"' > backup.sql
```

建议每天用 `cron` 备份，并把备份文件放到其他目录或下载到本地。

### 7. 域名与备案（可选）

本实验要求网站能够在线访问并在校园网内访问，**使用服务器公网 IP（如 `http://8.148.247.169/`）即可满足要求，并不强制购买域名**。

如果后续希望使用自己的域名：

- 服务器位于中国内地，**使用域名访问必须先完成 ICP 备案**；
- 域名解析：添加 `A` 记录指向服务器公网 IP；
- 备案通过后，在 Nginx 增加 443 监听并配置 HTTPS 证书（可使用 Let's Encrypt / Certbot）；
- 网站底部按规范展示 ICP 备案号，并在通过后完成公安联网备案。

> 个人备案对网站内容有要求；“在线购物”内容可能被要求补充材料或按单位备案。若决定购买域名，提交前先问阿里云备案客服或老师，避免备案被驳回影响提交。

---

## 八、自动化测试

```bash
pip install -r requirements-dev.txt
pytest -q
```

当前测试覆盖：

- 首页、商品搜索、分类筛选、商品详情
- 注册、登录、注销、未登录跳转
- 购物车加入商品、结算、创建订单、模拟支付
- 支付后扣减库存、订单状态变为已付款、产生邮件记录
- 订单历史、订单取消
- 管理员商品新增、编辑、删除
- 管理员订单状态流转、发货邮件记录
- 管理员统计页面、邮件记录页面
- 管理员客户管理、客户浏览日志与购买日志
- 普通顾客访问后台返回 403
- CSRF 缺失时 POST 请求返回 400
- 管理员表单页面渲染

本次开发测试结果：`9 passed`。

---

## 九、实验报告与截图清单

报告模板请使用课程 QQ 群共享文件夹中的模板。建议报告中包含：

1. 实验题目与要求；
2. 设计思路：架构、数据表、主要流程；
3. 关键代码：用户认证、购物车与订单、模拟支付与邮件、管理员统计；
4. 功能测试：
   - 顾客注册 / 登录 / 注销
   - 商品查询（关键词、分类）
   - 加入购物车、修改数量
   - 提交订单、模拟支付、查看订单状态与历史
   - 邮件确认
   - 管理员商品增删改查
   - 订单管理、发货
   - 销售统计报表
5. 应用部署：详细步骤与截图；
6. 在线地址、测试账号和口令。

### 建议截图

- 服务器购买/实例页面
- 防火墙放行 22 / 80 / 443
- `docker compose ps` 显示运行状态
- 网站首页、商品列表、商品详情
- 注册 / 登录页面
- 购物车、结算页面
- 模拟支付页面、支付成功后的订单详情
- 邮箱收到的订单确认邮件
- 管理员后台首页、销售统计图表
- 商品列表、编辑商品
- 订单列表、订单详情、发货状态
- 邮件记录页面
- 校园网访问网站

---

## 十、常见问题

### Docker 拉取镜像超时

Docker Hub 在国内可能无法直接访问。解决方式：

- 使用阿里云容器镜像服务个人版镜像加速器；
- 或配置可用的 registry mirror；
- 配置后重启 Docker：`systemctl restart docker`。

### MySQL 启动失败

```bash
docker compose logs db
```

常见原因：密码为空、磁盘不足、MySQL 初始化时间不够。首次启动请等待健康检查通过，并确保 `.env` 中 `MYSQL_PASSWORD`、`MYSQL_ROOT_PASSWORD` 不为空。

### 邮件发送失败

- 检查 `MAIL_PASSWORD` 是否为 SMTP 授权码，而不是 QQ 密码；
- 检查端口与 SSL/TLS 配置是否匹配；
- 查看管理员后台“邮件记录”中的错误信息；
- 确认服务器可以访问 `smtp.qq.com:465`；
- 阿里云服务器建议使用 465/587，不要用 25。

### 页面样式没有加载

检查 Nginx 是否正常运行、`/static/` 是否正确映射：

```bash
docker compose ps
docker compose logs web
```

### 域名无法访问

- 国内服务器：先确认 ICP 备案是否已通过；
- 确认域名 A 记录是否指向公网 IP；
- 确认安全组/防火墙已放行 80/443；
- 备案通过前，域名不能提前对外访问。

---

## 十一、安全与合规说明

- 本项目为课程实验演示系统，支付为模拟支付，不接入真实支付渠道；
- 不要将 `.env` 提交到 Git；
- 生产部署请修改默认 `SECRET_KEY`、测试账号密码和数据库密码；
- 建议在 Google/Gitee 仓库的 README 上写入真实学号和姓名，方便老师核验；
- 代码和报告请自己理解并能讲解，避免与同学雷同。

---

## 十二、已知限制

- 支付为模拟流程，不发生真实扣款；
- 邮件是否送达取决于 SMTP 服务商与收件邮箱；
- 未实现商品图片上传，管理员通过图片 URL 指定商品图片；
- 未实现并发库存锁；课程实验场景下使用简单的库存检查与扣减；
- 数据库结构变更未使用迁移框架，使用 `db.create_all()` 初始化。
