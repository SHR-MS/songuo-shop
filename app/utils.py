from urllib.parse import urljoin, urlparse

import secrets
from datetime import datetime

from flask import request


def is_safe_url(target):
    """只允许跳转到本站地址，防止 open redirect。"""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc


def generate_order_no():
    return "SG" + datetime.now().strftime("%Y%m%d%H%M%S") + secrets.token_hex(2).upper()
