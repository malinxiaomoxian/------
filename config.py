"""统一配置加载。

优先级：环境变量 > Streamlit secrets > 默认值。
密钥等敏感信息只从 env / secrets 读取，不硬编码、不写日志。
"""
from __future__ import annotations

import os
from pathlib import Path

try:  # python-dotenv 可选
    from dotenv import load_dotenv

    load_dotenv()
except Exception:  # pragma: no cover - dotenv 缺失时忽略
    pass

BASE_DIR = Path(__file__).resolve().parent

# 固定五维：显示名称与结果表字段名的映射顺序
DIMENSIONS = ["情绪状态", "压力应对", "自我认知", "人际支持", "生活适应"]

# 维度名 -> assessment_result 分数列名
DIMENSION_FIELD = {
    "情绪状态": "emotion_score",
    "压力应对": "stress_score",
    "自我认知": "self_score",
    "人际支持": "social_score",
    "生活适应": "life_score",
}

# 内容长度限制（需求 4.1 U-05）
MAX_POST_LEN = 1000
MAX_COMMENT_LEN = 500

# 密码最小长度（需求 Q-04 当前口径：仅校验长度）
MIN_PASSWORD_LEN = 6


def _get(key: str, default: str | None = None) -> str | None:
    """先读环境变量，再读 st.secrets，最后回退默认值。"""
    if key in os.environ and os.environ[key] != "":
        return os.environ[key]
    try:
        import streamlit as st

        if key in st.secrets:  # type: ignore[operator]
            value = st.secrets[key]
            if value not in (None, ""):
                return str(value)
    except Exception:
        pass
    return default


def get_database_url() -> str:
    """返回数据库连接串。默认使用项目目录下的 SQLite。"""
    url = _get("DATABASE_URL")
    if url:
        return url
    db_path = (BASE_DIR / "psy.db").as_posix()
    return f"sqlite:///{db_path}"


def get_ai_config() -> dict[str, str | None]:
    """返回 AI 接口配置。缺项由调用方判定是否可用。"""
    return {
        "base_url": _get("AI_BASE_URL"),
        "model": _get("AI_MODEL"),
        "api_key": _get("AI_API_KEY"),
    }


def ai_configured() -> bool:
    cfg = get_ai_config()
    return bool(cfg["base_url"] and cfg["model"] and cfg["api_key"])
