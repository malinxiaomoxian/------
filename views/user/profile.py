"""个人信息页（用户 U-06 / 管理员 A-07 共用）。"""
from __future__ import annotations

from services import user_service


def render(st) -> None:
    user_id = st.session_state["user_id"]
    st.markdown("## ⚙️ 个人信息")

    user = user_service.get_user(user_id)
    if not user:
        st.error("用户信息异常，请重新登录。")
        return

    st.text_input("用户名", value=user.username, disabled=True)

    st.markdown("### 修改昵称")
    with st.form("update_nickname_form"):
        nickname = st.text_input("昵称", value=user.nickname, key="profile_nickname")
        if st.form_submit_button("保存昵称"):
            ok, msg = user_service.update_nickname(user_id, nickname)
            if ok:
                st.session_state["nickname"] = nickname.strip()
                st.success(msg)
                st.rerun()
            else:
                st.error(msg)

    st.divider()
    st.markdown("### 修改密码")
    with st.form("change_password_form"):
        old = st.text_input("旧密码", type="password", key="pwd_old")
        new = st.text_input("新密码", type="password", key="pwd_new")
        confirm = st.text_input("确认新密码", type="password", key="pwd_confirm")
        if st.form_submit_button("修改密码"):
            ok, msg = user_service.change_password(user_id, old, new, confirm)
            if ok:
                st.success(msg)
            else:
                st.error(msg)
