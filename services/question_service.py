"""题库服务：查询、修改题干、删除（维度不可改）；AI 出题批量新增。"""
from __future__ import annotations

from config import DIMENSIONS
from database import get_session
from models import Question
from services.questionnaire_service import is_question_in_current_questionnaire


def _clean(value: str | None) -> str:
    return (value or "").strip()


def list_questions(keyword: str = "", dimension: str = "") -> list[Question]:
    session = get_session()
    try:
        q = session.query(Question)
        keyword = _clean(keyword)
        if keyword:
            q = q.filter(Question.stem.like(f"%{keyword}%"))
        if dimension and dimension in DIMENSIONS:
            q = q.filter(Question.dimension == dimension)
        return q.order_by(Question.question_id.asc()).all()
    finally:
        session.close()


def get_question(question_id: int) -> Question | None:
    session = get_session()
    try:
        return session.query(Question).filter(Question.question_id == question_id).first()
    finally:
        session.close()


def update_stem(question_id: int, stem: str) -> tuple[bool, str]:
    stem = _clean(stem)
    if not stem:
        return False, "题干不能为空"
    session = get_session()
    try:
        question = session.query(Question).filter(Question.question_id == question_id).first()
        if not question:
            return False, "题目不存在"
        question.stem = stem  # 维度保持不可修改
        session.commit()
        return True, "题干已更新"
    except Exception:
        session.rollback()
        return False, "更新失败，请稍后重试"
    finally:
        session.close()


def delete_question(question_id: int) -> tuple[bool, str]:
    if is_question_in_current_questionnaire(question_id):
        return False, "该题目正被当前已发布的问卷引用，无法删除"
    session = get_session()
    try:
        question = session.query(Question).filter(Question.question_id == question_id).first()
        if not question:
            return False, "题目不存在"
        session.delete(question)
        session.commit()
        return True, "题目已删除"
    except Exception:
        session.rollback()
        return False, "删除失败，请稍后重试"
    finally:
        session.close()


def questions_by_dimension() -> dict[str, list[Question]]:
    """按五维分组返回全部题目，供组卷页分区展示。"""
    session = get_session()
    try:
        result: dict[str, list[Question]] = {d: [] for d in DIMENSIONS}
        for q in session.query(Question).order_by(Question.question_id.asc()).all():
            result.setdefault(q.dimension, []).append(q)
        return result
    finally:
        session.close()


def create_questions(dimension: str, stems: list[str]) -> int:
    """AI 出题批量入库。跳过空题干与同维度完全相同的题干，返回实际新增数。"""
    if dimension not in DIMENSIONS:
        return 0
    session = get_session()
    try:
        existing = {
            stem
            for (stem,) in session.query(Question.stem)
            .filter(Question.dimension == dimension)
            .all()
        }
        added = 0
        for stem in stems:
            stem = _clean(stem)
            if not stem or stem in existing:
                continue
            session.add(Question(dimension=dimension, stem=stem))
            existing.add(stem)
            added += 1
        session.commit()
        return added
    except Exception:
        session.rollback()
        return 0
    finally:
        session.close()
