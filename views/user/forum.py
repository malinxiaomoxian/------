"""用户端：匿名树洞（发帖、评论、两级回复）。"""
from __future__ import annotations

from config import MAX_COMMENT_LEN, MAX_POST_LEN
from services import forum_service
from views.common import format_dt


def render(st) -> None:
    st.markdown("## 🌳 匿名树洞")
    st.caption("在这里匿名分享心情与想法。请友善交流，共同维护温暖氛围。")
    user_id = st.session_state["user_id"]

    with st.expander("✍️ 发布新帖子", expanded=False):
        with st.form("new_post_form"):
            content = st.text_area(
                "内容", max_chars=MAX_POST_LEN, height=120, key="new_post_content"
            )
            if st.form_submit_button("发布", type="primary"):
                ok, msg = forum_service.create_post(user_id, content)
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    posts = forum_service.list_posts()
    if not posts:
        st.info("树洞里还没有帖子，来发布第一条吧。")
        return

    st.divider()
    for p in posts:
        with st.container(border=True):
            st.markdown(f"**{p['anonymous_name']}**　·　{format_dt(p['created_at'])}")
            st.write(p["content"])
            st.caption(f"💬 评论 {p['comment_count']} 条")

            with st.expander("查看评论与回复"):
                detail = forum_service.get_post(p["post_id"])
                comments = detail.get("comments", []) if detail else []
                if not comments:
                    st.caption("还没有评论，来说点什么吧。")
                else:
                    _render_comments(st, p["post_id"], comments, user_id)

                with st.form(key=f"comment_form_{p['post_id']}"):
                    text = st.text_input(
                        "写下你的评论",
                        key=f"comment_text_{p['post_id']}",
                        max_chars=MAX_COMMENT_LEN,
                    )
                    if st.form_submit_button("发表评论"):
                        ok, msg = forum_service.add_comment(user_id, p["post_id"], text)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


def _render_comments(st, post_id: int, comments: list[dict], user_id: int) -> None:
    for c in comments:
        st.markdown(f"**{c['anonymous_name']}**　·　{format_dt(c['created_at'])}")
        st.write(c["content"])
        for reply in c.get("replies", []):
            st.markdown(
                f"> ↳ **{reply['anonymous_name']}**　·　{format_dt(reply['created_at'])}\n"
                f"> {reply['content']}"
            )
        with st.form(key=f"reply_form_{c['comment_id']}"):
            text = st.text_input(
                "回复这条评论",
                key=f"reply_text_{c['comment_id']}",
                max_chars=MAX_COMMENT_LEN,
            )
            if st.form_submit_button("回复"):
                ok, msg = forum_service.add_comment(
                    user_id, post_id, text, parent_comment_id=c["comment_id"]
                )
                if ok:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)
        st.divider()
