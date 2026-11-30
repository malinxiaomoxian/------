"""用户端：答题页（分页、进度、必答校验、定位未答题）。"""
from __future__ import annotations

from services import assessment_service, questionnaire_service

OPTIONS = [1, 2, 3, 4, 5]
LABELS = {1: "完全不符合", 2: "不太符合", 3: "一般", 4: "比较符合", 5: "非常符合"}


def render(st) -> None:
    category_id = st.session_state.get("active_category_id")
    category_name = st.session_state.get("active_category_name", "")
    if not category_id:
        st.session_state["assess_stage"] = "list"
        st.rerun()
        return

    view = questionnaire_service.get_questionnaire_view(category_id)
    if not view or not view["items"]:
        st.warning("该分类暂无可作答的问卷，可能已下架。")
        if st.button("返回分类列表"):
            st.session_state["assess_stage"] = "list"
            st.rerun()
        return

    items = view["items"]
    n = len(items)
    answers: dict = st.session_state.setdefault("quiz_answers", {})
    idx = st.session_state.get("quiz_index", 0)
    idx = max(0, min(idx, n - 1))
    st.session_state["quiz_index"] = idx

    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.markdown(f"## 📝 {category_name}")
    with top_right:
        if st.button("退出测评", width="stretch"):
            st.session_state["assess_stage"] = "list"
            st.session_state.pop("quiz_answers", None)
            st.rerun()

    answered = sum(1 for it in items if it["question_id"] in answers)
    st.progress(answered / n if n else 0.0, text=f"已完成 {answered} / {n} 题")

    item = items[idx]
    st.markdown(f"**第 {idx + 1} 题 / 共 {n} 题　·　{category_name}**")
    st.markdown(f"#### {item['stem']}")

    prev = answers.get(item["question_id"])
    index = OPTIONS.index(prev) if prev in OPTIONS else None
    val = st.radio(
        "请选择",
        options=OPTIONS,
        index=index,
        format_func=lambda v: f"{v} · {LABELS[v]}",
        key=f"radio_{item['question_id']}",
        label_visibility="collapsed",
    )
    if val is not None:
        answers[item["question_id"]] = val
    else:
        answers.pop(item["question_id"], None)

    st.write("")
    col_prev, col_mid, col_next = st.columns([1, 2, 1])
    with col_prev:
        if st.button("⬅ 上一题", key="quiz_prev", disabled=(idx == 0), width="stretch"):
            st.session_state["quiz_index"] = idx - 1
            st.rerun()
    with col_mid:
        st.caption(f"第 {idx + 1} / {n} 题")
    with col_next:
        if st.button("下一题 ➡", key="quiz_next", disabled=(idx == n - 1), width="stretch"):
            st.session_state["quiz_index"] = idx + 1
            st.rerun()

    st.divider()
    if st.button("提交测评", key="quiz_submit", type="primary", width="stretch"):
        unanswered = [
            i for i, it in enumerate(items) if it["question_id"] not in answers
        ]
        if unanswered:
            st.session_state["quiz_index"] = unanswered[0]
            st.error(f"还有 {len(unanswered)} 道题未作答，已定位到第 {unanswered[0] + 1} 题。")
            st.rerun()
            return

        ok, msg, result_id = assessment_service.submit_assessment(
            st.session_state["user_id"],
            category_id,
            view["questionnaire_id"],
            items,
            answers,
        )
        if ok:
            st.session_state["last_result_id"] = result_id
            st.session_state["assess_stage"] = "result"
            st.session_state.pop("quiz_answers", None)
            st.session_state.pop("quiz_index", None)
            st.rerun()
        else:
            st.error(msg)  # 保留已答内容，便于重试
