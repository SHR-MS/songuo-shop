import re

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .models import User
from .utils import is_safe_url

auth_bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("shop.home"))

    if request.method == "POST":
        username = (request.form.get("username") or "").strip()
        email = (request.form.get("email") or "").strip().lower()
        password = request.form.get("password") or ""
        confirm_password = request.form.get("confirm_password") or ""

        errors = []
        if not USERNAME_RE.match(username):
            errors.append("用户名需为 3～20 位字母、数字或下划线。")
        if not EMAIL_RE.match(email):
            errors.append("请输入有效的邮箱地址。")
        if len(password) < 6:
            errors.append("密码长度至少为 6 位。")
        if password != confirm_password:
            errors.append("两次输入的密码不一致。")

        if not errors:
            existing = User.query.filter(
                or_(User.username == username, User.email == email)
            ).first()
            if existing:
                errors.append("用户名或邮箱已被注册，请更换后重试。")

        if not errors:
            user = User(username=username, email=email, role="customer")
            user.set_password(password)
            db.session.add(user)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                errors.append("用户名或邮箱已被注册，请更换后重试。")
            else:
                login_user(user, remember=True)
                flash("注册成功，欢迎来到松果小铺！", "success")
                return redirect(url_for("shop.home"))

        for error in errors:
            flash(error, "error")

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("shop.home"))

    next_page = request.args.get("next") or request.form.get("next")

    if request.method == "POST":
        identifier = (request.form.get("username") or "").strip()
        password = request.form.get("password") or ""
        user = User.query.filter(
            or_(User.username == identifier, User.email == identifier)
        ).first()

        if user and user.check_password(password):
            login_user(user, remember=request.form.get("remember") == "on")
            flash("登录成功，欢迎回来。", "success")
            if not is_safe_url(next_page):
                next_page = None
            if not next_page:
                next_page = (
                    url_for("admin.dashboard") if user.is_admin else url_for("shop.home")
                )
            return redirect(next_page)

        flash("用户名/邮箱或密码错误，请重试。", "error")

    return render_template("login.html", next_page=next_page)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    logout_user()
    flash("已退出登录。", "info")
    return redirect(url_for("shop.home"))
