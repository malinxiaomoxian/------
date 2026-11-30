"""用户端：测试模块分类 + 测评流程入口（列表 / 答题 / 结果 由本文件调度）。"""
from __future__ import annotations

from services import category_service


def render(st) -> None:
    stage = st.session_state.get("assess_stage", "list")
    if stage == "quiz":
        from views.user import quiz

        quiz.render(st)
        return
    if stage == "result":
        from views.user import result

        result.render(st)
        return

    _render_list(st)


def _render_list(st) -> None:
    st.markdown("## 📋 测试分类")
    st.caption("选择一个已发布问卷的测评分类开始作答。")

    categories = category_service.list_published_categories()
    if not categories:
        st.info("暂无可用的测评分类，请稍后再来。")
        return

    for cat in categories:
        with st.container(border=True):
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{cat.name}**")
                st.caption("已完成组卷发布 · 随时可开始")
            with col2:
                if st.button("开始测评", key=f"start_{cat.category_id}", width="stretch"):
                    st.session_state["assess_stage"] = "quiz"
                    st.session_state["active_category_id"] = cat.category_id
                    st.session_state["active_category_name"] = cat.name
                    st.session_state["quiz_answers"] = {}
                    st.session_state["quiz_index"] = 0
                    st.rerun()
