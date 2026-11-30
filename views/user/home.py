"""用户端：首页。"""
from __future__ import annotations

from config import DIMENSIONS
from services import assessment_service
from views.common import DISCLAIMER, format_dt


def render(st) -> None:
    st.markdown(f"## 你好，{st.session_state['nickname']} 👋")
    st.caption("欢迎使用心理健康自助测评系统")

    results = assessment_service.get_user_results(st.session_state["user_id"])

    st.markdown("### 我的最近测评")
    if not results:
        st.info("你还没有完成过测评。前往「测试测评」选择一个分类开始作答吧。")
    else:
        for r in results[:5]:
            with st.container(border=True):
                col1, col2, col3 = st.columns([3, 2, 1])
                with col1:
                    st.markdown(f"**{r['category_name']}**")
                with col2:
                    st.caption(format_dt(r["assessed_at"]))
                with col3:
                    if st.button("查看", key=f"home_view_{r['result_id']}", width="stretch"):
                        st.session_state["assess_stage"] = "result"
                        st.session_state["last_result_id"] = r["result_id"]
                        st.session_state["user_nav"] = "测试测评"
                        st.rerun()
                dims = "　".join(f"{d} {r['scores'][d]:.1f}" for d in DIMENSIONS)
                st.caption(dims)

    st.divider()
    st.warning(DISCLAIMER)
