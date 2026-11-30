"""管理员端：题库管理（A-04）。查询、修改题干、删除；维度不可改、不可新增。

含 AI 智能出题：管理员选维度、叙述出题要求并指定数量，AI 生成后直接入库，
题库列表与组卷发布自动可见。
"""
from __future__ import annotations

import streamlit as st

from config import DIMENSIONS, ai_configured
from services import ai_service, question_service


@st.dialog("🎉 生成成功", width="small")
def _show_ai_success(added: int, dim: str) -> None:
    """AI 出题成功弹窗。点击「知道了」关闭并清除会话标记。"""
    st.markdown(
        f"""
        <div style="background:linear-gradient(135deg,#e8f5e9 0%,#dcedc8 100%);
                    border:1px solid #a5d6a7;border-radius:14px;
                    padding:20px 16px;text-align:center;margin-bottom:8px;">
            <div style="font-size:42px;line-height:1.1;">✅</div>
            <div style="font-size:20px;font-weight:700;color:#1b5e20;margin-top:6px;">
                AI 题目生成成功
            </div>
            <div style="font-size:15px;color:#2e7d32;margin-top:10px;line-height:1.7;">
                已生成并入库 <b style="font-size:18px;">{added}</b> 道「{dim}」题目<br>
                可在题库列表与「组卷发布」中查看并选用
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if st.button("知道了", type="primary", width="stretch"):
        st.session_state.pop("ai_gen_ok", None)
        st.rerun()


def render(st) -> None:
    if st.session_state.get("ai_gen_ok"):
        _show_ai_success(st.session_state["ai_gen_ok"]["added"], st.session_state["ai_gen_ok"]["dim"])

    st.markdown("## 📚 题库管理")
    st.caption("题目固定按五维组织，维度不可修改；可用 AI 智能出题补充题库，题目可修改题干或删除。")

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

    with st.expander("🤖 AI 智能出题"):
        if not ai_configured():
            st.info(
                "AI 接口未配置，无法使用智能出题。请在 .streamlit/secrets.toml 中配置 "
                "AI_BASE_URL、AI_MODEL、AI_API_KEY 后重启应用。"
            )
        else:
            with st.form("ai_gen_form"):
                gen_dim = st.selectbox("生成维度", DIMENSIONS)
                gen_desc = st.text_area(
                    "出题要求（叙述想要的题目内容、角度、场景等）",
                    placeholder="例如：面向大一新生入学适应场景，围绕宿舍关系与孤独感出题",
                    height=80,
                )
                gen_count = st.slider("生成数量", 1, 10, 3)
                submitted = st.form_submit_button("🤖 开始生成", type="primary")
            if submitted:
                desc = (gen_desc or "").strip()
                if not desc:
                    st.error("请先填写出题要求。")
                else:
                    with st.spinner("AI 生成中，最长等待 30 秒…"):
                        stems = ai_service.generate_questions(gen_dim, desc, gen_count)
                    if not stems:
                        st.error("生成失败：AI 未返回有效题目（可能超时、接口异常或返回格式不符合要求）。")
                    else:
                        added = question_service.create_questions(gen_dim, stems)
                        if added:
                            st.session_state["ai_gen_ok"] = {"added": added, "dim": gen_dim}
                            st.rerun()
                        else:
                            st.warning("AI 返回的题目与题库中已有题目完全重复，未入库。")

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
