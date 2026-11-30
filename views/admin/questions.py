"""管理员端：题库管理（A-04）。查询、修改题干、删除；维度不可改、不可新增。"""
from __future__ import annotations

from config import DIMENSIONS
from services import question_service


def render(st) -> None:
    st.markdown("## 📚 题库管理")
    st.caption("题目固定按五维组织，维度创建后不可修改；仅可修改题干或删除。")

    with st.form("admin_question_search_form"):
        c1, c2, c3 = st.columns([3, 2, 1])
        keyword = c1.text_input("按题干关键词查询")
        dimension = c2.selectbox("维度", options=["全部"] + DIMENSIONS)
        c3.write("")
        c3.form_submit_button("查询")
    st.session_state["admin_q_keyword"] = keyword
    st.session_state["admin_q_dimension"] = dimension

    keyword = st.session_state.get("admin_q_keyword", "")
    dimension = st.session_state.get("admin_q_dimension", "全部")
    dim_filter = "" if dimension == "全部" else dimension

    questions = question_service.list_questions(keyword, dim_filter)
    st.caption(f"共 {len(questions)} 道题")

    for q in questions:
        preview = q.stem if len(q.stem) <= 34 else q.stem[:34] + "…"
        with st.expander(f"[{q.dimension}] {preview}"):
            with st.form(key=f"edit_q_{q.question_id}"):
                st.text_input("所属维度（不可修改）", value=q.dimension, disabled=True)
                stem = st.text_area("题干", value=q.stem, height=80)
                if st.form_submit_button("保存题干"):
                    ok, msg = question_service.update_stem(q.question_id, stem)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()

            if st.session_state.get("confirm_delete_q") == q.question_id:
                st.warning("确定删除该题目？被当前问卷引用的题目将无法删除。")
                cc1, cc2 = st.columns(2)
                if cc1.button("确认删除", key=f"delq_yes_{q.question_id}", type="primary"):
                    ok, msg = question_service.delete_question(q.question_id)
                    st.session_state.pop("confirm_delete_q", None)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()
                if cc2.button("取消", key=f"delq_no_{q.question_id}"):
                    st.session_state.pop("confirm_delete_q", None)
                    st.rerun()
            else:
                if st.button("删除题目", key=f"delq_{q.question_id}"):
                    st.session_state["confirm_delete_q"] = q.question_id
                    st.rerun()
