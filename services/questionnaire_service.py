"""问卷服务：组卷发布、下架、读取当前问卷。"""
from __future__ import annotations

from config import DIMENSIONS
from database import get_session
from models import Category, Question, Questionnaire, QuestionnaireItem


def get_questionnaire_view(category_id: int) -> dict | None:
    """读取某分类当前问卷（含题目），返回可直接使用的字典；无问卷返回 None。"""
    session = get_session()
    try:
        q = (
            session.query(Questionnaire)
            .filter(Questionnaire.category_id == category_id)
            .first()
        )
        if not q:
            return None
        rows = (
            session.query(QuestionnaireItem, Question)
            .join(Question, Question.question_id == QuestionnaireItem.question_id)
            .filter(QuestionnaireItem.questionnaire_id == q.questionnaire_id)
            .order_by(QuestionnaireItem.sort_no.asc())
            .all()
        )
        return {
            "questionnaire_id": q.questionnaire_id,
            "category_id": q.category_id,
            "published_at": q.published_at,
            "items": [
                {
                    "question_id": qn.question_id,
                    "dimension": qn.dimension,
                    "stem": qn.stem,
                    "sort_no": item.sort_no,
                }
                for item, qn in rows
            ],
        }
    finally:
        session.close()


def is_question_in_current_questionnaire(question_id: int) -> bool:
    """题目是否被当前任一已发布问卷引用。"""
    session = get_session()
    try:
        return (
            session.query(QuestionnaireItem)
            .filter(QuestionnaireItem.question_id == question_id)
            .first()
            is not None
        )
    finally:
        session.close()


def publish(category_id: int | None, question_ids: list[int]) -> tuple[bool, str]:
    """组卷发布：校验通过后以事务替换该分类当前问卷。

    校验：选择了分类、题目非空且不重复、题目存在、五维各至少一题。
    """
    if not category_id:
        return False, "请先选择要发布到的分类"
    ids = list(question_ids or [])
    if not ids:
        return False, "请至少选择一道题目"
    if len(set(ids)) != len(ids):
        return False, "存在重复题目，请检查后重试"

    session = get_session()
    try:
        category = (
            session.query(Category).filter(Category.category_id == category_id).first()
        )
        if not category:
            return False, "所选分类不存在"

        questions = (
            session.query(Question).filter(Question.question_id.in_(ids)).all()
        )
        found_ids = {q.question_id for q in questions}
        missing = set(ids) - found_ids
        if missing:
            return False, "存在不存在的题目，请刷新后重试"

        by_id = {q.question_id: q for q in questions}
        covered = {by_id[qid].dimension for qid in ids}
        missing_dims = [d for d in DIMENSIONS if d not in covered]
        if missing_dims:
            return False, f"以下维度尚未选题：{'、'.join(missing_dims)}"

        # 事务：删除旧问卷（级联旧关联）后写入新问卷
        old = (
            session.query(Questionnaire)
            .filter(Questionnaire.category_id == category_id)
            .first()
        )
        if old:
            session.query(QuestionnaireItem).filter(
                QuestionnaireItem.questionnaire_id == old.questionnaire_id
            ).delete(synchronize_session=False)
            session.delete(old)
            session.flush()

        new_q = Questionnaire(category_id=category_id)
        session.add(new_q)
        session.flush()

        # 按五维分组排序，保证题序稳定
        order = {}
        for idx, qid in enumerate(ids):
            order[qid] = idx
        sort_no = 0
        for dim in DIMENSIONS:
            dim_ids = sorted(
                [qid for qid in ids if by_id[qid].dimension == dim],
                key=lambda qid: order[qid],
            )
            for qid in dim_ids:
                session.add(
                    QuestionnaireItem(
                        questionnaire_id=new_q.questionnaire_id,
                        question_id=qid,
                        sort_no=sort_no,
                    )
                )
                sort_no += 1

        session.commit()
        return True, "发布成功"
    except Exception:
        session.rollback()
        return False, "发布失败，已回滚，原问卷未改变"
    finally:
        session.close()


def unpublish(category_id: int) -> tuple[bool, str]:
    """下架：删除该分类当前问卷及其题目关联。历史测评结果保留（问卷字段置空）。"""
    session = get_session()
    try:
        q = (
            session.query(Questionnaire)
            .filter(Questionnaire.category_id == category_id)
            .first()
        )
        if not q:
            return False, "该分类当前没有已发布的问卷"
        session.query(QuestionnaireItem).filter(
            QuestionnaireItem.questionnaire_id == q.questionnaire_id
        ).delete(synchronize_session=False)
        session.delete(q)
        session.commit()
        return True, "已下架该分类的测试题"
    except Exception:
        session.rollback()
        return False, "下架失败，请稍后重试"
    finally:
        session.close()
