"""匿名树洞论坛服务：发帖、评论、两级回复，管理员增删改查。"""
from __future__ import annotations

import random

from config import MAX_COMMENT_LEN, MAX_POST_LEN
from database import get_session
from models import Comment, Post, User

_ANON_WORDS = [
    "清风", "明月", "微光", "远山", "晚星", "青竹", "流云", "晨露",
    "孤舟", "暖阳", "细雨", "红豆", "白鹭", "松涛", "星野", "山茶",
]


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _new_anonymous_name() -> str:
    return f"匿名·{random.choice(_ANON_WORDS)}"


def _validate_content(content: str, limit: int, label: str) -> str | None:
    if not content:
        return f"{label}内容不能为空"
    if len(content) > limit:
        return f"{label}内容不能超过 {limit} 字"
    return None


# ---------------- 发帖 ----------------


def create_post(user_id: int, content: str) -> tuple[bool, str]:
    content = _clean(content)
    err = _validate_content(content, MAX_POST_LEN, "帖子")
    if err:
        return False, err
    session = get_session()
    try:
        session.add(
            Post(
                user_id=user_id,
                anonymous_name=_new_anonymous_name(),
                content=content,
            )
        )
        session.commit()
        return True, "发布成功"
    except Exception:
        session.rollback()
        return False, "发布失败，请稍后重试"
    finally:
        session.close()


def list_posts(include_author: bool = False) -> list[dict]:
    """帖子列表。include_author=True 时附带真实发布者（仅后台使用）。"""
    session = get_session()
    try:
        rows = (
            session.query(Post, User)
            .join(User, User.user_id == Post.user_id)
            .order_by(Post.created_at.desc())
            .all()
        )
        counts = _comment_counts(session, [p.post_id for p, _ in rows])
        result = []
        for post, user in rows:
            item = {
                "post_id": post.post_id,
                "anonymous_name": post.anonymous_name,
                "content": post.content,
                "created_at": post.created_at,
                "comment_count": counts.get(post.post_id, 0),
            }
            if include_author:
                item["author"] = f"{user.nickname}（{user.username}）"
            result.append(item)
        return result
    finally:
        session.close()


def _comment_counts(session, post_ids: list[int]) -> dict[int, int]:
    if not post_ids:
        return {}
    rows = (
        session.query(Comment.post_id, Comment.comment_id)
        .filter(Comment.post_id.in_(post_ids))
        .all()
    )
    counts: dict[int, int] = {}
    for pid, _ in rows:
        counts[pid] = counts.get(pid, 0) + 1
    return counts


def get_post(post_id: int, include_author: bool = False) -> dict | None:
    session = get_session()
    try:
        row = (
            session.query(Post, User)
            .join(User, User.user_id == Post.user_id)
            .filter(Post.post_id == post_id)
            .first()
        )
        if not row:
            return None
        post, user = row
        data = {
            "post_id": post.post_id,
            "anonymous_name": post.anonymous_name,
            "content": post.content,
            "created_at": post.created_at,
        }
        if include_author:
            data["author"] = f"{user.nickname}（{user.username}）"
        data["comments"] = _build_comment_tree(session, post_id, include_author)
        return data
    finally:
        session.close()


def _build_comment_tree(session, post_id: int, include_author: bool) -> list[dict]:
    rows = (
        session.query(Comment, User)
        .outerjoin(User, User.user_id == Comment.user_id)
        .filter(Comment.post_id == post_id)
        .order_by(Comment.created_at.asc())
        .all()
    )
    nodes: dict[int, dict] = {}
    top_level: list[dict] = []
    for comment, user in rows:
        node = {
            "comment_id": comment.comment_id,
            "anonymous_name": "匿名",
            "content": comment.content,
            "created_at": comment.created_at,
            "parent_comment_id": comment.parent_comment_id,
            "replies": [],
        }
        if include_author and user is not None:
            node["author"] = f"{user.nickname}（{user.username}）"
        nodes[comment.comment_id] = node

    for node in nodes.values():
        parent_id = node["parent_comment_id"]
        if parent_id and parent_id in nodes:
            nodes[parent_id]["replies"].append(node)
        else:
            top_level.append(node)
    return top_level


# ---------------- 评论 ----------------


def add_comment(
    user_id: int, post_id: int, content: str, parent_comment_id: int | None = None
) -> tuple[bool, str]:
    content = _clean(content)
    err = _validate_content(content, MAX_COMMENT_LEN, "评论")
    if err:
        return False, err
    session = get_session()
    try:
        if not session.query(Post).filter(Post.post_id == post_id).first():
            return False, "帖子不存在"
        if parent_comment_id is not None:
            parent = (
                session.query(Comment)
                .filter(Comment.comment_id == parent_comment_id)
                .first()
            )
            if not parent:
                return False, "回复的评论不存在"
            if parent.post_id != post_id:
                return False, "不能回复其他帖子的评论"
            if parent.parent_comment_id is not None:
                return False, "回复最多两级，不能再回复回复"
        session.add(
            Comment(
                post_id=post_id,
                user_id=user_id,
                parent_comment_id=parent_comment_id,
                content=content,
            )
        )
        session.commit()
        return True, "评论成功"
    except Exception:
        session.rollback()
        return False, "评论失败，请稍后重试"
    finally:
        session.close()


# ---------------- 管理员论坛管理 ----------------


def admin_update_post(post_id: int, content: str) -> tuple[bool, str]:
    content = _clean(content)
    err = _validate_content(content, MAX_POST_LEN, "帖子")
    if err:
        return False, err
    session = get_session()
    try:
        post = session.query(Post).filter(Post.post_id == post_id).first()
        if not post:
            return False, "帖子不存在"
        post.content = content
        session.commit()
        return True, "帖子已更新"
    except Exception:
        session.rollback()
        return False, "更新失败，请稍后重试"
    finally:
        session.close()


def admin_delete_post(post_id: int) -> tuple[bool, str]:
    session = get_session()
    try:
        post = session.query(Post).filter(Post.post_id == post_id).first()
        if not post:
            return False, "帖子不存在"
        session.query(Comment).filter(Comment.post_id == post_id).delete(
            synchronize_session=False
        )
        session.delete(post)
        session.commit()
        return True, "帖子及其评论已删除"
    except Exception:
        session.rollback()
        return False, "删除失败，请稍后重试"
    finally:
        session.close()


def admin_update_comment(comment_id: int, content: str) -> tuple[bool, str]:
    content = _clean(content)
    err = _validate_content(content, MAX_COMMENT_LEN, "评论")
    if err:
        return False, err
    session = get_session()
    try:
        comment = session.query(Comment).filter(Comment.comment_id == comment_id).first()
        if not comment:
            return False, "评论不存在"
        comment.content = content
        session.commit()
        return True, "评论已更新"
    except Exception:
        session.rollback()
        return False, "更新失败，请稍后重试"
    finally:
        session.close()


def admin_delete_comment(comment_id: int) -> tuple[bool, str]:
    """删除评论，并级联删除其下回复（若为一级评论）。"""
    session = get_session()
    try:
        comment = session.query(Comment).filter(Comment.comment_id == comment_id).first()
        if not comment:
            return False, "评论不存在"
        session.query(Comment).filter(
            Comment.parent_comment_id == comment_id
        ).delete(synchronize_session=False)
        session.delete(comment)
        session.commit()
        return True, "评论已删除"
    except Exception:
        session.rollback()
        return False, "删除失败，请稍后重试"
    finally:
        session.close()
