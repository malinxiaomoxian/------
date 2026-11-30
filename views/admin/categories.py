"""管理员端：分类管理（A-03，含下架与删除校验）。"""
from __future__ import annotations

from services import category_service, questionnaire_service
from views.common import format_dt


def render(st) -> None:
    st.markdown("## 🗂️ 测试分类管理")

    with st.expander("➕ 新增分类", expanded=False):
        with st.form("admin_create_category_form"):
            name = st.text_input("分类名称")
            if st.form_submit_button("创建分类", type="primary"):
                ok, msg = category_service.create_category(name)
                (st.success if ok else st.error)(msg)
                if ok:
                    st.rerun()

    with st.form("admin_category_search_form"):
        c1, c2 = st.columns([4, 1])
        keyword = c1.text_input("按名称查询", label_visibility="collapsed")
        c2.form_submit_button("查询")
    st.session_state["admin_category_keyword"] = keyword
    keyword = st.session_state.get("admin_category_keyword", "")

    categories = category_service.list_categories(keyword)
    st.caption(f"共 {len(categories)} 个分类")

    for cat in categories:
        published = category_service.has_questionnaire(cat.category_id)
        status = "已发布问卷" if published else "未发布"
        with st.expander(f"{cat.name} · {status}"):
            st.caption(f"创建时间：{format_dt(cat.created_at)}")

            with st.form(key=f"rename_cat_{cat.category_id}"):
                new_name = st.text_input("分类名称", value=cat.name)
                if st.form_submit_button("修改名称"):
                    ok, msg = category_service.rename_category(cat.category_id, new_name)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()

            if published:
                st.markdown("**下架测试题**")
                st.caption("下架将删除该分类当前问卷（历史测评分数保留）。")
                if st.button("下架测试题", key=f"unpub_{cat.category_id}"):
                    ok, msg = questionnaire_service.unpublish(cat.category_id)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()

            st.markdown("**删除分类**")
            st.caption("删除前需先下架问卷；存在历史测评记录时无法删除。")
            if st.session_state.get("confirm_delete_cat") == cat.category_id:
                cc1, cc2 = st.columns(2)
                if cc1.button("确认删除", key=f"delcat_yes_{cat.category_id}", type="primary"):
                    ok, msg = category_service.delete_category(cat.category_id)
                    st.session_state.pop("confirm_delete_cat", None)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()
                if cc2.button("取消", key=f"delcat_no_{cat.category_id}"):
                    st.session_state.pop("confirm_delete_cat", None)
                    st.rerun()
            else:
                if st.button("删除分类", key=f"delcat_{cat.category_id}"):
                    st.session_state["confirm_delete_cat"] = cat.category_id
                    st.rerun()
