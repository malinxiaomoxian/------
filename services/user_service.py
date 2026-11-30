"""用户服务：注册、登录信息维护、管理员用户管理。"""
from __future__ import annotations

from auth import hash_password, validate_password, verify_password
from database import get_session
from models import ROLE_USER, AssessmentResult, Comment, Post, User

MIN_NICKNAME_LEN = 1
MAX_NICKNAME_LEN = 50
MAX_USERNAME_LEN = 50


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _validate_username(username: str) -> str | None:
    if not username:
        return "用户名不能为空"
    if len(username) > MAX_USERNAME_LEN:
        return f"用户名不能超过 {MAX_USERNAME_LEN} 个字符"
    return None


def _validate_nickname(nickname: str) -> str | None:
    if not nickname:
        return "昵称不能为空"
    if len(nickname) > MAX_NICKNAME_LEN:
        return f"昵称不能超过 {MAX_NICKNAME_LEN} 个字符"
    return None


def register(username: str, password: str, confirm: str, nickname: str) -> tuple[bool, str]:
    """用户自助注册。角色固定为普通用户。"""
    username = _clean(username)
    nickname = _clean(nickname)
    err = _validate_username(username) or _validate_nickname(nickname) or validate_password(password)
    if err:
        return False, err
    if password != confirm:
        return False, "两次输入的密码不一致"

    session = get_session()
    try:
        if session.query(User).filter(User.username == username).first():
            return False, "用户名已存在"
        session.add(
            User(
                username=username,
                password_hash=hash_password(password),
                nickname=nickname,
                role=ROLE_USER,
                status="active",
            )
        )
        session.commit()
        return True, "注册成功，请登录"
    except Exception:
        session.rollback()
        return False, "注册失败，请稍后重试"
    finally:
        session.close()


def get_user(user_id: int) -> User | None:
    session = get_session()
    try:
        return session.query(User).filter(User.user_id == user_id).first()
    finally:
        session.close()


def update_nickname(user_id: int, nickname: str) -> tuple[bool, str]:
    nickname = _clean(nickname)
    err = _validate_nickname(nickname)
    if err:
        return False, err
    session = get_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False, "用户不存在"
        user.nickname = nickname
        session.commit()
        return True, "昵称已更新"
    except Exception:
        session.rollback()
        return False, "更新失败，请稍后重试"
    finally:
        session.close()


def change_password(
    user_id: int, old_password: str, new_password: str, confirm: str
) -> tuple[bool, str]:
    session = get_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False, "用户不存在"
        if not verify_password(old_password, user.password_hash):
            return False, "旧密码不正确"
        err = validate_password(new_password)
        if err:
            return False, err
        if new_password != confirm:
            return False, "两次输入的新密码不一致"
        user.password_hash = hash_password(new_password)
        session.commit()
        return True, "密码已修改"
    except Exception:
        session.rollback()
        return False, "修改失败，请稍后重试"
    finally:
        session.close()


# ---------------- 管理员用户管理 ----------------


def admin_list_users(keyword: str = "") -> list[User]:
    session = get_session()
    try:
        q = session.query(User)
        keyword = _clean(keyword)
        if keyword:
            like = f"%{keyword}%"
            q = q.filter((User.username.like(like)) | (User.nickname.like(like)))
        return q.order_by(User.user_id.asc()).all()
    finally:
        session.close()


def admin_create_user(
    username: str, password: str, nickname: str
) -> tuple[bool, str]:
    username = _clean(username)
    nickname = _clean(nickname)
    err = _validate_username(username) or _validate_nickname(nickname) or validate_password(password)
    if err:
        return False, err
    session = get_session()
    try:
        if session.query(User).filter(User.username == username).first():
            return False, "用户名已存在"
        session.add(
            User(
                username=username,
                password_hash=hash_password(password),
                nickname=nickname,
                role=ROLE_USER,
                status="active",
            )
        )
        session.commit()
        return True, "用户已创建"
    except Exception:
        session.rollback()
        return False, "创建失败，请稍后重试"
    finally:
        session.close()


def admin_reset_password(user_id: int, new_password: str) -> tuple[bool, str]:
    err = validate_password(new_password)
    if err:
        return False, err
    session = get_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False, "用户不存在"
        user.password_hash = hash_password(new_password)
        session.commit()
        return True, "密码已重置"
    except Exception:
        session.rollback()
        return False, "重置失败，请稍后重试"
    finally:
        session.close()


def admin_delete_user(user_id: int) -> tuple[bool, str]:
    """物理删除用户，并级联删除其测评结果、帖子、评论（事务）。"""
    session = get_session()
    try:
        user = session.query(User).filter(User.user_id == user_id).first()
        if not user:
            return False, "用户不存在"
        if user.role == "admin":
            return False, "不能删除管理员账号"
        # 显式级联，保证跨数据库一致
        session.query(AssessmentResult).filter(
            AssessmentResult.user_id == user_id
        ).delete(synchronize_session=False)
        session.query(Comment).filter(Comment.user_id == user_id).delete(
            synchronize_session=False
        )
        session.query(Post).filter(Post.user_id == user_id).delete(
            synchronize_session=False
        )
        session.delete(user)
        session.commit()
        return True, "用户及其相关数据已删除"
    except Exception:
        session.rollback()
        return False, "删除失败，请稍后重试"
    finally:
        session.close()
