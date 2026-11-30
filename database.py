"""数据库引擎、会话与建表。

默认 SQLite；通过 DATABASE_URL 可切换 PostgreSQL。
"""
from __future__ import annotations

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker, Session

from config import get_database_url


class Base(DeclarativeBase):
    """SQLAlchemy 2.0 声明式基类。"""


_url = get_database_url()
_is_sqlite = _url.startswith("sqlite")

engine = create_engine(
    _url,
    echo=False,
    future=True,
    connect_args={"check_same_thread": False} if _is_sqlite else {},
)


if _is_sqlite:

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _record):  # noqa: ANN001
        """开启外键约束，使 ON DELETE 行为生效。"""
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Session:
    """返回一个新的会话。调用方负责关闭（建议用 with 或 try/finally）。"""
    return SessionLocal()


def init_db() -> None:
    """建表（若不存在）。导入 models 以确保模型已注册到 Base.metadata。"""
    import models  # noqa: F401  确保模型注册

    Base.metadata.create_all(bind=engine)
