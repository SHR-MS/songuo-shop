from decimal import Decimal

from flask import current_app
from flask_mail import Message

from .constants import ORDER_STATUS_LABELS
from .extensions import db, mail
from .models import EmailLog


def _fmt_money(value):
    try:
        return f"¥{Decimal(str(value if value is not None else 0)):.2f}"
    except Exception:
        return "¥0.00"


def _build_email_content(order, event):
    site_name = current_app.config.get("SITE_NAME", "松果小铺")
    original_recipient = order.user.email
    override = (current_app.config.get("MAIL_TO_OVERRIDE") or "").strip()
    recipient = override or original_recipient

    intro = [
        f"您好，{order.user.username}：",
        "",
        f"感谢您在{site_name}下单。",
        "",
        f"订单号：{order.order_no}",
        f"订单状态：{ORDER_STATUS_LABELS.get(order.status, order.status)}",
        "",
    ]

    if event == "paid":
        subject = f"【{site_name}】订单 {order.order_no} 支付成功"
        intro.extend(
            [
                "您的订单已通过模拟支付完成付款。",
                "我们会尽快为您备货发货，发货后会再次发送邮件通知。",
                "",
            ]
        )
    elif event == "shipped":
        subject = f"【{site_name}】订单 {order.order_no} 已发货"
        intro.extend(
            [
                "您的订单已发货，请留意查收。",
                "本邮件用于确认发货，如需查询订单状态可登录网站查看。",
                "",
            ]
        )
    else:
        raise ValueError(f"Unsupported email event: {event}")

    lines = []
    lines.append("商品明细：")
    for item in order.items:
        lines.append(
            f"  - {item.product_name} × {item.quantity}  小计 {_fmt_money(item.subtotal)}"
        )
    lines.append("")
    lines.append(f"订单合计：{_fmt_money(order.total_amount)}")
    lines.append("")
    lines.append("收货信息：")
    lines.append(f"  收货人：{order.shipping_name}")
    lines.append(f"  联系电话：{order.shipping_phone}")
    lines.append(f"  收货地址：{order.shipping_address}")
    lines.append("")
    lines.append("支付方式：模拟支付（课程实验项目，不产生真实交易）")
    lines.append("")
    lines.append("——")
    lines.append(f"{site_name} · 网络应用架构设计与开发课程实验")
    lines.append("本邮件由系统自动发送，请勿直接回复。")

    body_lines = intro + lines
    if override and override != original_recipient:
        body_lines.insert(0, f"【演示模式】本邮件原定发送给 {original_recipient}，当前统一转发至 {recipient}。")
        body_lines.insert(1, "")

    return subject, "\n".join(body_lines), recipient, original_recipient


def send_order_email(order, event):
    """发送并记录订单邮件；返回 (status, error)。

    status 取值：sent / suppressed / failed。
    """
    subject, body, recipient, _original_recipient = _build_email_content(order, event)
    sender = (
        current_app.config.get("MAIL_DEFAULT_SENDER")
        or current_app.config.get("MAIL_USERNAME")
        or None
    )

    log = EmailLog(
        order_id=order.id,
        recipient=recipient,
        subject=subject,
        body=body,
        status="pending",
    )
    db.session.add(log)
    db.session.commit()

    if (
        current_app.config.get("MAIL_SUPPRESS_SEND")
        or not current_app.config.get("MAIL_SERVER")
        or not sender
    ):
        log.status = "suppressed"
        log.error = "未配置完整的 SMTP 信息，邮件仅记录、未实际发送"
        db.session.commit()
        return log.status, log.error

    try:
        message = Message(
            subject=subject,
            sender=sender,
            recipients=[recipient],
            body=body,
        )
        mail.send(message)
        log.status = "sent"
        log.error = None
    except Exception as exc:  # SMTP 失败不能阻断订单流程
        log.status = "failed"
        log.error = str(exc)[:1000]
    db.session.commit()
    return log.status, log.error or ""
