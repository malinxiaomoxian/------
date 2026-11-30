"""初始化脚本：建表、灌入题库、默认管理员、示例分类。

用法：python seed_data.py
脚本可重复执行：已存在的数据不会重复插入。
"""
from __future__ import annotations

from auth import hash_password
from config import DIMENSIONS
from database import get_session, init_db
from models import ROLE_ADMIN, Category, Question, User

QUESTION_BANK: dict[str, list[str]] = {
    "情绪状态": [
        "最近我大多数时候心情平稳、愉悦。",
        "我能够较好地调节自己的负面情绪。",
        "遇到不开心的事，我能较快恢复平静。",
        "我对自己的情绪有比较清晰的认识。",
        "我很少被焦虑或烦躁长时间困扰。",
    ],
    "压力应对": [
        "面对压力时，我能找到有效的应对方法。",
        "我能合理安排时间，避免被任务压垮。",
        "遇到困难时，我倾向于积极寻找解决办法。",
        "我能识别自己的压力来源并加以调整。",
        "即使任务繁重，我也能保持基本的节奏。",
    ],
    "自我认知": [
        "我了解自己的优点和不足。",
        "我能接纳不完美的自己。",
        "我对自己的能力和价值有合理的信心。",
        "我比较清楚自己想要什么。",
        "我能比较客观地看待自己的表现。",
    ],
    "人际支持": [
        "遇到困难时，我有人可以倾诉。",
        "我能与身边的人建立并维持良好的关系。",
        "我感到被家人或朋友理解和支持。",
        "我愿意主动向他人寻求帮助。",
        "我在人际交往中感到较为自在。",
    ],
    "生活适应": [
        "我能较好地适应环境或生活的变化。",
        "我的日常作息比较有规律。",
        "我能在学习/工作与休息之间保持平衡。",
        "我对目前的生活总体感到满意。",
        "面对新环境或新任务，我能较快进入状态。",
    ],
}

DEFAULT_ADMIN = {"username": "admin", "password": "admin123", "nickname": "系统管理员"}
SAMPLE_CATEGORIES = ["新生适应测评", "职场压力测评"]


def seed() -> None:
    init_db()
    session = get_session()
    try:
        # 1) 题库
        added_q = 0
        for dimension in DIMENSIONS:
            for stem in QUESTION_BANK.get(dimension, []):
                exists = (
                    session.query(Question)
                    .filter(Question.dimension == dimension, Question.stem == stem)
                    .first()
                )
                if not exists:
                    session.add(Question(dimension=dimension, stem=stem))
                    added_q += 1

        # 2) 默认管理员
        admin = session.query(User).filter(User.username == DEFAULT_ADMIN["username"]).first()
        if not admin:
            session.add(
                User(
                    username=DEFAULT_ADMIN["username"],
                    password_hash=hash_password(DEFAULT_ADMIN["password"]),
                    nickname=DEFAULT_ADMIN["nickname"],
                    role=ROLE_ADMIN,
                    status="active",
                )
            )

        # 3) 示例分类
        for name in SAMPLE_CATEGORIES:
            if not session.query(Category).filter(Category.name == name).first():
                session.add(Category(name=name))

        session.commit()

        total_q = session.query(Question).count()
        print("初始化完成：")
        print(f"  题库题目总数：{total_q}（本次新增 {added_q}）")
        print(f"  默认管理员：{DEFAULT_ADMIN['username']} / {DEFAULT_ADMIN['password']}（请尽快修改密码）")
        print(f"  示例分类：{', '.join(SAMPLE_CATEGORIES)}")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


if __name__ == "__main__":
    seed()
