"""管理员端：按五维选题并发布（A-05）。"""
from __future__ import annotations

from config import DIMENSIONS
from services import category_service, question_service, questionnaire_service


def render(st) -> None:
    st.markdown("## 🧩 组卷发布")
    st.caption("按五维分区勾选题目，选择分类后一键发布；发布将替换该分类当前问卷。")

    categories = category_service.list_categories()
    if not categories:
        st.info("尚无分类，请先在「分类管理」中创建分类。")
        return

    name_to_id = {c.name: c.category_id for c in categories}
    selected_name = st.selectbox(
        "发布到分类", options=["请选择分类"] + list(name_to_id.keys())
    )
    category_id = name_to_id.get(selected_name)

    if category_id:
        current = questionnaire_service.get_questionnaire_view(category_id)
        if current:
            st.info(
                f"该分类当前已发布 {len(current['items'])} 道题，发布后将整体替换。"
            )
        else:
            st.caption("该分类当前未发布问卷。")

    by_dim = question_service.questions_by_dimension()
    selected_ids: list[int] = []
    per_dim_count: dict[str, int] = {}

    st.divider()
    for dim in DIMENSIONS:
        questions = by_dim.get(dim, [])
        st.markdown(f"### {dim}（{len(questions)} 题）")
        if not questions:
            st.caption("该维度暂无题目，请先在题库中补充或联系管理员初始化。")
            per_dim_count[dim] = 0
            continue
        count = 0
        for q in questions:
            checked = st.checkbox(q.stem, key=f"pub_q_{q.question_id}")
            if checked:
                selected_ids.append(q.question_id)
                count += 1
        per_dim_count[dim] = count

    st.divider()
    cols = st.columns(len(DIMENSIONS))
    for col, dim in zip(cols, DIMENSIONS):
        col.metric(dim, per_dim_count.get(dim, 0))

    missing = [d for d, c in per_dim_count.items() if c == 0]
    if missing:
        st.warning(f"以下维度尚未选题：{'、'.join(missing)}。每个维度至少需要 1 题。")

    if st.button("一键发布题目", type="primary", width="stretch"):
        ok, msg = questionnaire_service.publish(category_id, selected_ids)
        if ok:
            st.success(f"{msg}（共 {len(selected_ids)} 题）")
        else:
            st.error(msg)
