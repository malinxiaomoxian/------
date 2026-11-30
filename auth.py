"""认证：密码哈希、登录会话与角色隔离。"""
from __future__ import annotations

import bcrypt

from config import MIN_PASSWORD_LEN
from database import get_session
from models import ROLE_ADMIN, ROLE_USER, User

SESSION_KEYS = ("user_id", "username", "nickname", "role")


def hash_password(plain: str) -> str:
    """返回 bcrypt 带盐哈希。bcrypt 仅使用前 72 字节，超长截断。"""
    raw = plain.encode("utf-8")[:72]
    return bcrypt.hashpw(raw, bcrypt.gensalt()).decode("utf-8")


def verify_password(plain: str, password_hash: str) -> bool:
    try:
        raw = plain.encode("utf-8")[:72]
        return bcrypt.checkpw(raw, password_hash.encode("utf-8"))
    except (ValueError, TypeError):
        return False


def authenticate(username: str, password: str, role: str) -> User | None:
    """校验用户名、密码与角色。成功返回 User，失败返回 None。"""
    session = get_session()
    try:
        user = (
            session.query(User)
            .filter(User.username == (username or "").strip(), User.role == role)
            .first()
        )
        if user and verify_password(password, user.password_hash):
            return user
        return None
    finally:
        session.close()


def validate_password(plain: str) -> str | None:
    """返回错误消息；合法返回 None。"""
    if not plain or len(plain) < MIN_PASSWORD_LEN:
        return f"密码长度至少为 {MIN_PASSWORD_LEN} 位"
    return None


def login_session(st, user: User) -> None:
    """把用户信息写入 Streamlit 会话。"""
    st.session_state["user_id"] = user.user_id
    st.session_state["username"] = user.username
    st.session_state["nickname"] = user.nickname
    st.session_state["role"] = user.role


def logout_session(st) -> None:
    for key in SESSION_KEYS:
        st.session_state.pop(key, None)
    # 清理答题等临时状态
    for key in list(st.session_state.keys()):
        if key.startswith("quiz_"):
            st.session_state.pop(key, None)


def is_logged_in(st) -> bool:
    return "user_id" in st.session_state and "role" in st.session_state


def current_role(st) -> str | None:
    return st.session_state.get("role")


def current_user_id(st) -> int | None:
    return st.session_state.get("user_id")
