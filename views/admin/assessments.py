"""管理员端：测试者测评信息（A-06）。"""
from __future__ import annotations

from config import DIMENSIONS
from services import assessment_service
from views.common import DISCLAIMER, build_radar, format_dt


def render(st) -> None:
    st.markdown("## 📈 测试者测评信息")
    st.caption("查看全部用户的测评记录（不含完整答题内容）。")

    with st.form("admin_assess_search_form"):
        c1, c2 = st.columns([4, 1])
        keyword = c1.text_input("按用户名或昵称查询", label_visibility="collapsed")
        c2.form_submit_button("查询")
    st.session_state["admin_assess_keyword"] = keyword
    keyword = st.session_state.get("admin_assess_keyword", "")

    results = assessment_service.list_all_results(keyword)
    st.caption(f"共 {len(results)} 条测评记录")
    if not results:
        st.info("暂无测评数据。")
        return

    rows = []
    for r in results:
        row = {
            "结果ID": r["result_id"],
            "用户": r["username"],
            "昵称": r["nickname"],
            "分类": r["category_name"],
        }
        for d in DIMENSIONS:
            row[d] = r["scores"][d]
        row["测评时间"] = format_dt(r["assessed_at"])
        rows.append(row)
    st.dataframe(rows, width="stretch", hide_index=True)

    st.divider()
    st.markdown("### 查看详情")
    label_map = {
        f"#{r['result_id']} · {r['nickname']}（{r['username']}） · {r['category_name']} · {format_dt(r['assessed_at'])}": r[
            "result_id"
        ]
        for r in results
    }
    chosen = st.selectbox("选择一条记录", options=list(label_map.keys()))
    if chosen:
        detail = assessment_service.get_result_detail(label_map[chosen])
        if not detail:
            st.error("记录不存在，数据异常。")
            return
        st.plotly_chart(build_radar(detail["scores"]), width="stretch")
        cols = st.columns(5)
        for col, dim in zip(cols, DIMENSIONS):
            col.metric(dim, f"{detail['scores'][dim]:.1f}")
        st.markdown("### AI 建议")
        if detail["suggestions"]:
            for i, s in enumerate(detail["suggestions"], 1):
                st.markdown(f"{i}. {s}")
        else:
            st.info("该记录无可用的 AI 建议。")
        st.caption(DISCLAIMER)
