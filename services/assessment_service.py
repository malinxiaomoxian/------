"""测评服务：五维计分、提交保存快照、查询结果。

计分公式（需求 5.2）：D = (Σxᵢ − n) / (4n) × 100，保留 1 位小数，范围 0–100，不算总分。
"""
from __future__ import annotations

import json

from config import DIMENSIONS, DIMENSION_FIELD
from database import get_session
from models import AssessmentResult, Category, User
from services import ai_service


def compute_dimension_score(values: list[int]) -> float:
    """单个维度计分。空列表返回 0.0。"""
    if not values:
        return 0.0
    n = len(values)
    total = sum(values)
    score = (total - n) / (4 * n) * 100
    # 限制在 0–100 并保留 1 位小数
    score = max(0.0, min(100.0, score))
    return round(score, 1)


def compute_scores(values_by_dimension: dict[str, list[int]]) -> dict[str, float]:
    """计算五维分数（缺维按 0 计，实际发布时保证各维至少 1 题）。"""
    return {
        dim: compute_dimension_score(values_by_dimension.get(dim, []))
        for dim in DIMENSIONS
    }


def _scores_from_row(row: AssessmentResult) -> dict[str, float]:
    return {dim: round(getattr(row, DIMENSION_FIELD[dim]), 1) for dim in DIMENSIONS}


def submit_assessment(
    user_id: int,
    category_id: int,
    questionnaire_id: int,
    items: list[dict],
    answers: dict[int, int],
) -> tuple[bool, str, int | None]:
    """提交测评：校验必答、计分、调用 AI、保存结果快照。

    返回 (成功, 消息, result_id)。
    """
    # 必答校验
    unanswered = [it["question_id"] for it in items if it["question_id"] not in answers]
    if unanswered:
        return False, "仍有题目未作答，请完成后再提交", None

    values_by_dim: dict[str, list[int]] = {d: [] for d in DIMENSIONS}
    for it in items:
        qid = it["question_id"]
        value = int(answers[qid])
        if value < 1 or value > 5:
            return False, "答案取值必须在 1–5 之间", None
        values_by_dim.setdefault(it["dimension"], []).append(value)

    scores = compute_scores(values_by_dim)

    session = get_session()
    try:
        category = session.query(Category).filter(Category.category_id == category_id).first()
        category_name = category.name if category else "心理测评"

        # 调用 AI 生成建议（失败返回 None，不影响结果）
        suggestions = ai_service.generate_suggestions(category_name, scores)
        suggestion_text = (
            json.dumps(suggestions, ensure_ascii=False) if suggestions else None
        )

        result = AssessmentResult(
            user_id=user_id,
            questionnaire_id=questionnaire_id,
            category_id=category_id,
            suggestion=suggestion_text,
            **{DIMENSION_FIELD[d]: scores[d] for d in DIMENSIONS},
        )
        session.add(result)
        session.commit()
        return True, "提交成功", result.result_id
    except Exception:
        session.rollback()
        return False, "提交失败，请重试", None
    finally:
        session.close()


def get_user_results(user_id: int) -> list[dict]:
    """用户本人的测评历史（结果页/历史列表用）。按时间倒序。"""
    session = get_session()
    try:
        rows = (
            session.query(AssessmentResult, Category)
            .join(Category, Category.category_id == AssessmentResult.category_id)
            .filter(AssessmentResult.user_id == user_id)
            .order_by(AssessmentResult.assessed_at.desc())
            .all()
        )
        return [
            {
                "result_id": r.result_id,
                "category_name": c.name,
                "scores": _scores_from_row(r),
                "assessed_at": r.assessed_at,
            }
            for r, c in rows
        ]
    finally:
        session.close()


def get_result_detail(result_id: int, user_id: int | None = None) -> dict | None:
    """结果详情。传入 user_id 时仅返回本人结果（权限约束）。"""
    session = get_session()
    try:
        row = (
            session.query(AssessmentResult, Category, User)
            .join(Category, Category.category_id == AssessmentResult.category_id)
            .join(User, User.user_id == AssessmentResult.user_id)
            .filter(AssessmentResult.result_id == result_id)
            .first()
        )
        if not row:
            return None
        result, category, user = row
        if user_id is not None and result.user_id != user_id:
            return None
        suggestions = None
        if result.suggestion:
            try:
                parsed = json.loads(result.suggestion)
                if isinstance(parsed, list):
                    suggestions = [str(s) for s in parsed]
            except json.JSONDecodeError:
                suggestions = None
        return {
            "result_id": result.result_id,
            "category_name": category.name,
            "username": user.username,
            "nickname": user.nickname,
            "scores": _scores_from_row(result),
            "suggestions": suggestions,
            "assessed_at": result.assessed_at,
        }
    finally:
        session.close()


def list_all_results(keyword: str = "") -> list[dict]:
    """管理员：全部测评记录列表（不含完整答案）。"""
    session = get_session()
    try:
        q = (
            session.query(AssessmentResult, Category, User)
            .join(Category, Category.category_id == AssessmentResult.category_id)
            .join(User, User.user_id == AssessmentResult.user_id)
        )
        keyword = (keyword or "").strip()
        if keyword:
            like = f"%{keyword}%"
            q = q.filter((User.username.like(like)) | (User.nickname.like(like)))
        q = q.order_by(AssessmentResult.assessed_at.desc())
        return [
            {
                "result_id": r.result_id,
                "username": u.username,
                "nickname": u.nickname,
                "category_name": c.name,
                "scores": _scores_from_row(r),
                "assessed_at": r.assessed_at,
            }
            for r, c, u in q.all()
        ]
    finally:
        session.close()
