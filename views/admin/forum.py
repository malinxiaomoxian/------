"""管理员端：树洞论坛增删改查（A-08）。后台可见发布者，前台匿名。"""
from __future__ import annotations

from config import MAX_COMMENT_LEN, MAX_POST_LEN
from services import forum_service
from views.common import format_dt


def render(st) -> None:
    st.markdown("## 🧹 论坛管理")
    st.caption("后台可见发布者身份；用户前台统一匿名展示。")

    with st.expander("➕ 发布帖子", expanded=False):
        with st.form("admin_new_post_form"):
            content = st.text_area("内容", max_chars=MAX_POST_LEN, height=100)
            if st.form_submit_button("发布", type="primary"):
                ok, msg = forum_service.create_post(st.session_state["user_id"], content)
                (st.success if ok else st.error)(msg)
                if ok:
                    st.rerun()

    posts = forum_service.list_posts(include_author=True)
    st.caption(f"共 {len(posts)} 条帖子")
    if not posts:
        st.info("暂无帖子。")
        return

    for p in posts:
        with st.container(border=True):
            st.markdown(
                f"**{p['author']}**　·　展示名 {p['anonymous_name']}　·　{format_dt(p['created_at'])}"
            )
            st.write(p["content"])

            with st.expander(f"管理帖子 #{p['post_id']}"):
                with st.form(key=f"admin_edit_post_{p['post_id']}"):
                    new_content = st.text_area(
                        "编辑内容", value=p["content"], max_chars=MAX_POST_LEN, height=90
                    )
                    if st.form_submit_button("保存修改"):
                        ok, msg = forum_service.admin_update_post(p["post_id"], new_content)
                        (st.success if ok else st.error)(msg)
                        if ok:
                            st.rerun()

                if st.session_state.get("confirm_del_post") == p["post_id"]:
                    st.warning("确定删除该帖子及其全部评论？")
                    cc1, cc2 = st.columns(2)
                    if cc1.button("确认删除", key=f"delpost_yes_{p['post_id']}", type="primary"):
                        ok, msg = forum_service.admin_delete_post(p["post_id"])
                        st.session_state.pop("confirm_del_post", None)
                        (st.success if ok else st.error)(msg)
                        if ok:
                            st.rerun()
                    if cc2.button("取消", key=f"delpost_no_{p['post_id']}"):
                        st.session_state.pop("confirm_del_post", None)
                        st.rerun()
                else:
                    if st.button("删除帖子", key=f"delpost_{p['post_id']}"):
                        st.session_state["confirm_del_post"] = p["post_id"]
                        st.rerun()

                st.markdown("##### 评论管理")
                detail = forum_service.get_post(p["post_id"], include_author=True)
                comments = detail.get("comments", []) if detail else []
                if not comments:
                    st.caption("暂无评论。")
                for c in comments:
                    _render_admin_comment(st, c, is_reply=False)
                    for reply in c.get("replies", []):
                        _render_admin_comment(st, reply, is_reply=True)


def _render_admin_comment(st, c: dict, is_reply: bool) -> None:
    prefix = "↳ " if is_reply else ""
    author = c.get("author", "未知")
    st.markdown(f"{prefix}**{author}**　·　{format_dt(c['created_at'])}")
    st.write(c["content"])

    with st.form(key=f"admin_edit_comment_{c['comment_id']}"):
        new_content = st.text_area(
            "编辑评论",
            value=c["content"],
            max_chars=MAX_COMMENT_LEN,
            height=70,
            key=f"edit_comment_text_{c['comment_id']}",
        )
        if st.form_submit_button("保存评论"):
            ok, msg = forum_service.admin_update_comment(c["comment_id"], new_content)
            (st.success if ok else st.error)(msg)
            if ok:
                st.rerun()

    if st.button("删除该评论", key=f"delcomment_{c['comment_id']}"):
        ok, msg = forum_service.admin_delete_comment(c["comment_id"])
        (st.success if ok else st.error)(msg)
        if ok:
            st.rerun()
    st.divider()
