"""管理员端：用户信息增删改查（A-02）。"""
from __future__ import annotations

from services import user_service
from views.common import format_dt


def render(st) -> None:
    st.markdown("## 👥 用户管理")

    # 新增用户
    with st.expander("➕ 新增用户", expanded=False):
        with st.form("admin_create_user_form"):
            c1, c2, c3 = st.columns(3)
            username = c1.text_input("用户名")
            nickname = c2.text_input("昵称")
            password = c3.text_input("初始密码", type="password")
            if st.form_submit_button("创建用户", type="primary"):
                ok, msg = user_service.admin_create_user(username, password, nickname)
                (st.success if ok else st.error)(msg)
                if ok:
                    st.rerun()

    with st.form("admin_user_search_form"):
        c1, c2 = st.columns([4, 1])
        keyword = c1.text_input("按用户名或昵称查询", label_visibility="collapsed")
        c2.form_submit_button("查询")
    st.session_state["admin_user_keyword"] = keyword
    keyword = st.session_state.get("admin_user_keyword", "")

    users = user_service.admin_list_users(keyword)
    st.caption(f"共 {len(users)} 个账号")

    for u in users:
        is_admin = u.role == "admin"
        title = f"{u.username}（{u.nickname}） · {'管理员' if is_admin else '普通用户'}"
        with st.expander(title):
            st.caption(f"注册时间：{format_dt(u.created_at)}　·　状态：{u.status}")

            with st.form(key=f"admin_nick_form_{u.user_id}"):
                new_nick = st.text_input("昵称", value=u.nickname)
                if st.form_submit_button("修改昵称"):
                    ok, msg = user_service.update_nickname(u.user_id, new_nick)
                    (st.success if ok else st.error)(msg)
                    if ok:
                        st.rerun()

            with st.form(key=f"admin_pwd_form_{u.user_id}"):
                new_pwd = st.text_input("重置密码", type="password")
                if st.form_submit_button("重置密码"):
                    ok, msg = user_service.admin_reset_password(u.user_id, new_pwd)
                    (st.success if ok else st.error)(msg)

            st.markdown("**删除用户**")
            if is_admin:
                st.caption("管理员账号不可在此删除。")
            else:
                if st.session_state.get("confirm_delete_user") == u.user_id:
                    st.warning(f"确定删除用户「{u.username}」？将级联删除其测评结果、帖子和评论。")
                    cc1, cc2 = st.columns(2)
                    if cc1.button("确认删除", key=f"del_yes_{u.user_id}", type="primary"):
                        ok, msg = user_service.admin_delete_user(u.user_id)
                        st.session_state.pop("confirm_delete_user", None)
                        (st.success if ok else st.error)(msg)
                        if ok:
                            st.rerun()
                    if cc2.button("取消", key=f"del_no_{u.user_id}"):
                        st.session_state.pop("confirm_delete_user", None)
                        st.rerun()
                else:
                    if st.button("删除", key=f"del_{u.user_id}"):
                        st.session_state["confirm_delete_user"] = u.user_id
                        st.rerun()
