"""用户端：结果页（五维雷达图 + 分数 + AI 建议 + 免责声明）。"""
from __future__ import annotations

from config import DIMENSIONS
from services import assessment_service
from views.common import DISCLAIMER, build_radar, format_dt


def render(st) -> None:
    result_id = st.session_state.get("last_result_id")
    if not result_id:
        st.session_state["assess_stage"] = "list"
        st.rerun()
        return

    detail = assessment_service.get_result_detail(
        result_id, user_id=st.session_state["user_id"]
    )
    if not detail:
        st.error("结果不存在或无权查看。")
        if st.button("返回分类列表"):
            _back_to_list(st)
        return

    st.markdown("## 📊 测评结果")
    st.caption(f"分类：{detail['category_name']}　·　{format_dt(detail['assessed_at'])}")

    st.plotly_chart(build_radar(detail["scores"]), width="stretch")

    cols = st.columns(5)
    for col, dim in zip(cols, DIMENSIONS):
        col.metric(dim, f"{detail['scores'][dim]:.1f}")

    st.divider()
    st.markdown("### 💡 AI 建议")
    if detail["suggestions"]:
        for i, s in enumerate(detail["suggestions"], 1):
            st.markdown(f"{i}. {s}")
    else:
        st.info("AI 建议暂时无法生成。")

    st.warning(DISCLAIMER)

    st.write("")
    col1, col2 = st.columns(2)
    with col1:
        if st.button("返回分类列表", width="stretch"):
            _back_to_list(st)
    with col2:
        if st.button("查看我的测评记录", width="stretch"):
            _back_to_list(st)
            st.session_state["user_nav"] = "首页"
            st.rerun()


def _back_to_list(st) -> None:
    st.session_state["assess_stage"] = "list"
    st.session_state.pop("active_category_id", None)
    st.session_state.pop("active_category_name", None)
    st.session_state.pop("last_result_id", None)
    st.rerun()
