FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Shanghai \
    PIP_INDEX_URL=https://mirrors.aliyun.com/pypi/simple/ \
    PIP_TRUSTED_HOST=mirrors.aliyun.com

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY wsgi.py init_db.py ./
COPY app ./app

EXPOSE 8000

CMD ["sh", "-c", "python init_db.py && gunicorn --workers 2 --bind 0.0.0.0:8000 --access-logfile - --error-logfile - wsgi:app"]
