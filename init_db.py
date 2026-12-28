import time

from sqlalchemy.exc import OperationalError

from app import create_app
from app.extensions import db
from app.seed import seed_data

app = create_app()


def init_database():
    with app.app_context():
        for attempt in range(1, 31):
            try:
                db.create_all()
                seed_data()
                print("数据库初始化完成（表结构、测试账号、商品和演示订单）。")
                return
            except OperationalError as exc:
                if attempt == 30:
                    raise
                print(f"等待数据库就绪... ({attempt}/30) {exc}")
                time.sleep(2)


if __name__ == "__main__":
    init_database()
