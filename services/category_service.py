"""测试模块分类服务。"""
from __future__ import annotations

from database import get_session
from models import AssessmentResult, Category, Questionnaire

MAX_NAME_LEN = 100


def _clean(value: str | None) -> str:
    return (value or "").strip()


def _validate_name(name: str) -> str | None:
    if not name:
        return "分类名称不能为空"
    if len(name) > MAX_NAME_LEN:
        return f"分类名称不能超过 {MAX_NAME_LEN} 个字符"
    return None


def list_categories(keyword: str = "") -> list[Category]:
    session = get_session()
    try:
        q = session.query(Category)
        keyword = _clean(keyword)
        if keyword:
            q = q.filter(Category.name.like(f"%{keyword}%"))
        return q.order_by(Category.category_id.asc()).all()
    finally:
        session.close()


def list_published_categories() -> list[Category]:
    """仅返回已发布问卷的分类（用户端可见入口）。"""
    session = get_session()
    try:
        return (
            session.query(Category)
            .join(Questionnaire, Questionnaire.category_id == Category.category_id)
            .order_by(Category.category_id.asc())
            .all()
        )
    finally:
        session.close()


def get_category(category_id: int) -> Category | None:
    session = get_session()
    try:
        return session.query(Category).filter(Category.category_id == category_id).first()
    finally:
        session.close()


def has_questionnaire(category_id: int) -> bool:
    session = get_session()
    try:
        return (
            session.query(Questionnaire)
            .filter(Questionnaire.category_id == category_id)
            .first()
            is not None
        )
    finally:
        session.close()


def create_category(name: str) -> tuple[bool, str]:
    name = _clean(name)
    err = _validate_name(name)
    if err:
        return False, err
    session = get_session()
    try:
        if session.query(Category).filter(Category.name == name).first():
            return False, "分类名称已存在"
        session.add(Category(name=name))
        session.commit()
        return True, "分类已创建"
    except Exception:
        session.rollback()
        return False, "创建失败，请稍后重试"
    finally:
        session.close()


def rename_category(category_id: int, name: str) -> tuple[bool, str]:
    name = _clean(name)
    err = _validate_name(name)
    if err:
        return False, err
    session = get_session()
    try:
        category = session.query(Category).filter(Category.category_id == category_id).first()
        if not category:
            return False, "分类不存在"
        duplicate = (
            session.query(Category)
            .filter(Category.name == name, Category.category_id != category_id)
            .first()
        )
        if duplicate:
            return False, "分类名称已存在"
        category.name = name
        session.commit()
        return True, "分类名称已更新"
    except Exception:
        session.rollback()
        return False, "更新失败，请稍后重试"
    finally:
        session.close()


def delete_category(category_id: int) -> tuple[bool, str]:
    """删除分类。

    规则（已与用户确认）：
    - 分类下仍有已发布问卷 -> 拒绝，提示先下架；
    - 分类下存在历史测评记录 -> 拒绝；
    - 否则删除。
    """
    session = get_session()
    try:
        category = session.query(Category).filter(Category.category_id == category_id).first()
        if not category:
            return False, "分类不存在"
        if (
            session.query(Questionnaire)
            .filter(Questionnaire.category_id == category_id)
            .first()
        ):
            return False, "该分类下仍有已发布的测试题，请先下架后再删除"
        if (
            session.query(AssessmentResult)
            .filter(AssessmentResult.category_id == category_id)
            .first()
        ):
            return False, "该分类下存在历史测评记录，无法删除"
        session.delete(category)
        session.commit()
        return True, "分类已删除"
    except Exception:
        session.rollback()
        return False, "删除失败，请稍后重试"
    finally:
        session.close()
