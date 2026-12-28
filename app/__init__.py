import hmac
import os
import secrets
from datetime import datetime
from decimal import Decimal, InvalidOperation

import click
from dotenv import load_dotenv
from flask import Flask, abort, render_template, request, session
from flask.cli import with_appcontext
from flask_login import current_user

from .constants import (
    EMAIL_STATUS_LABELS,
    ORDER_STATUS_CLASS,
    ORDER_STATUS_LABELS,
)
from .extensions import db, login_manager, mail

load_dotenv()


def _env_bool(name, default=False):
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _env_int(name, default):
    try:
        return int(os.environ.get(name, default))
    except (TypeError, ValueError):
        return default


def create_app(test_config=None):
    app = Flask(__name__)

    mail_server = (os.environ.get("MAIL_SERVER") or "").strip()
    mail_username = (os.environ.get("MAIL_USERNAME") or "").strip()
    mail_sender = (os.environ.get("MAIL_DEFAULT_SENDER") or "").strip() or mail_username

    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "dev-secret-key-change-me"),
        SITE_NAME="松果小铺",
        SQLALCHEMY_DATABASE_URI=os.environ.get("DATABASE_URL", "sqlite:///shop.db"),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True},
        MAIL_SERVER=mail_server,
        MAIL_PORT=_env_int("MAIL_PORT", 465),
        MAIL_USE_SSL=_env_bool("MAIL_USE_SSL", True),
        MAIL_USE_TLS=_env_bool("MAIL_USE_TLS", False),
        MAIL_USERNAME=mail_username or None,
        MAIL_PASSWORD=os.environ.get("MAIL_PASSWORD") or None,
        MAIL_DEFAULT_SENDER=mail_sender or None,
        MAIL_SUPPRESS_SEND=not bool(mail_server),
        MAIL_TO_OVERRIDE=(os.environ.get("MAIL_TO_OVERRIDE") or "").strip(),
        CSRF_ENABLED=True,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE="Lax",
        MAX_CONTENT_LENGTH=8 * 1024 * 1024,
    )

    if test_config:
        app.config.update(test_config)

    if not app.config.get("MAIL_SERVER"):
        app.config["MAIL_SUPPRESS_SEND"] = True

    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    login_manager.init_app(app)
    mail.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "请先登录后再继续操作。"
    login_manager.login_message_category = "warning"
    login_manager.session_protection = "strong"

    from . import models  # noqa: F401  (确保模型注册到 SQLAlchemy)
    from .admin import admin_bp
    from .auth import auth_bp
    from .shop import shop_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")

    @login_manager.user_loader
    def load_user(user_id):
        try:
            return db.session.get(models.User, int(user_id))
        except (TypeError, ValueError):
            return None

    # ---------- CSRF ----------
    def csrf_token():
        token = session.get("_csrf_token")
        if not token:
            token = secrets.token_urlsafe(32)
            session["_csrf_token"] = token
        return token

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def csrf_protect():
        if not app.config.get("CSRF_ENABLED", True):
            return
        if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
            session_token = session.get("_csrf_token")
            form_token = request.form.get("csrf_token")
            if (
                not session_token
                or not form_token
                or not hmac.compare_digest(session_token, form_token)
            ):
                abort(400, description="请求校验失败，请返回页面后重试。")

    # ---------- 模板过滤器 ----------
    @app.template_filter("money")
    def money_filter(value):
        try:
            amount = Decimal(str(value if value is not None else 0))
        except (InvalidOperation, ValueError, TypeError):
            amount = Decimal("0.00")
        return f"¥{amount:,.2f}"

    @app.template_filter("status_label")
    def status_label_filter(status):
        return ORDER_STATUS_LABELS.get(status, status)

    @app.template_filter("status_class")
    def status_class_filter(status):
        return ORDER_STATUS_CLASS.get(status, "pending")

    @app.template_filter("email_status_label")
    def email_status_label_filter(status):
        return EMAIL_STATUS_LABELS.get(status, status)

    @app.template_filter("datetime_fmt")
    def datetime_fmt_filter(value):
        if not value:
            return "—"
        return value.strftime("%Y-%m-%d %H:%M")

    @app.template_filter("date_fmt")
    def date_fmt_filter(value):
        if not value:
            return "—"
        return value.strftime("%Y-%m-%d")

    @app.context_processor
    def inject_layout():
        cart_count = 0
        if current_user.is_authenticated:
            try:
                cart_count = (
                    db.session.query(db.func.coalesce(db.func.sum(models.CartItem.quantity), 0))
                    .filter(models.CartItem.user_id == current_user.id)
                    .scalar()
                    or 0
                )
            except Exception:
                db.session.rollback()
                cart_count = 0
        return {
            "site_name": app.config.get("SITE_NAME", "松果小铺"),
            "current_year": datetime.now().year,
            "cart_count": int(cart_count),
        }

    # ---------- 错误页 ----------
    @app.errorhandler(400)
    def bad_request(error):
        return (
            render_template(
                "errors/error.html",
                code=400,
                title="请求无效",
                message=getattr(error, "description", "请求格式不正确，请返回后重试。"),
            ),
            400,
        )

    @app.errorhandler(403)
    def forbidden(error):
        return (
            render_template(
                "errors/error.html",
                code=403,
                title="无权访问",
                message="这个页面需要管理员权限。",
            ),
            403,
        )

    @app.errorhandler(404)
    def not_found(error):
        return (
            render_template(
                "errors/error.html",
                code=404,
                title="页面不存在",
                message="你访问的商品或页面不存在，可能已经被移除。",
            ),
            404,
        )

    @app.errorhandler(500)
    def server_error(error):
        app.logger.exception("Internal server error")
        db.session.rollback()
        return (
            render_template(
                "errors/error.html",
                code=500,
                title="服务器出错",
                message="服务器暂时出了点问题，请稍后重试。",
            ),
            500,
        )

    @app.route("/healthz")
    def healthz():
        return {"status": "ok", "site": app.config.get("SITE_NAME")}

    # ---------- CLI ----------
    @app.cli.command("init-db")
    @with_appcontext
    def init_db_command():
        from .seed import seed_data

        db.create_all()
        seed_data()
        click.echo("数据库初始化完成（含演示数据和测试账号）。")

    return app
