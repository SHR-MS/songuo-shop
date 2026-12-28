ORDER_STATUS_LABELS = {
    "pending_payment": "待付款",
    "paid": "已付款",
    "shipped": "已发货",
    "completed": "已完成",
    "cancelled": "已取消",
}

ORDER_STATUS_CLASS = {
    "pending_payment": "pending",
    "paid": "paid",
    "shipped": "shipped",
    "completed": "completed",
    "cancelled": "cancelled",
}

# 管理员可以执行的订单状态流转
ORDER_TRANSITIONS = {
    "pending_payment": ["cancelled"],
    "paid": ["shipped"],
    "shipped": ["completed"],
    "completed": [],
    "cancelled": [],
}

# 计入销售额的订单状态
SALES_STATUSES = ("paid", "shipped", "completed")

EMAIL_STATUS_LABELS = {
    "sent": "已发送",
    "suppressed": "未发送（未配置SMTP）",
    "failed": "发送失败",
}
