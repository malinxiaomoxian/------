"""应用入口：会话校验、角色路由与侧边导航。

运行：streamlit run app.py
"""
from __future__ import annotations

import streamlit as st

import views.common as common
from auth import current_role, is_logged_in, logout_session
from database import init_db
from models import ROLE_ADMIN, ROLE_USER
from views.admin import assessments as admin_assessments
from views.admin import categories as admin_categories
from views.admin import forum as admin_forum
from views.admin import profile as admin_profile
from views.admin import publish as admin_publish
from views.admin import questions as admin_questions
from views.admin import users as admin_users
from views.user import categories as user_categories
from views.user import forum as user_forum
from views.user import home as user_home
from views.user import profile as user_profile

st.set_page_config(page_title="心理测评系统", page_icon="🧠", layout="wide")
init_db()

if not is_logged_in(st):
    common.render_auth_page(st)
    st.stop()

role = current_role(st)
nickname = st.session_state.get("nickname", "")

if role == ROLE_USER:
    pages = ["首页", "测试测评", "匿名树洞", "个人信息"]
    page_key = "user_page"
else:
    pages = ["用户管理", "分类管理", "题库管理", "组卷发布", "测评信息", "论坛管理", "个人信息"]
    page_key = "admin_page"

if page_key not in st.session_state:
    st.session_state[page_key] = pages[0]
current_page = st.session_state[page_key]

with st.sidebar:
    st.markdown("## 🧠 心理测评系统")
    st.markdown(f"👤 **{nickname}**")
    st.caption("管理员" if role == ROLE_ADMIN else "普通用户")
    st.divider()
    for p in pages:
        is_active = p == current_page
        if st.button(
            p,
            key=f"nav_{page_key}_{p}",
            width="stretch",
            type="primary" if is_active else "secondary",
        ):
            if p != current_page:
                st.session_state[page_key] = p
                # 切换到测试测评时，退出已结束的结果视图
                if p == "测试测评" and st.session_state.get("assess_stage") == "result":
                    st.session_state["assess_stage"] = "list"
                    st.session_state.pop("last_result_id", None)
                st.rerun()
    st.divider()
    if st.button("退出登录", width="stretch"):
        logout_session(st)
        st.rerun()

current_page = st.session_state[page_key]

if role == ROLE_USER:
    if current_page == "首页":
        user_home.render(st)
    elif current_page == "测试测评":
        user_categories.render(st)
    elif current_page == "匿名树洞":
        user_forum.render(st)
    elif current_page == "个人信息":
        user_profile.render(st)
else:
    if current_page == "用户管理":
        admin_users.render(st)
    elif current_page == "分类管理":
        admin_categories.render(st)
    elif current_page == "题库管理":
        admin_questions.render(st)
    elif current_page == "组卷发布":
        admin_publish.render(st)
    elif current_page == "测评信息":
        admin_assessments.render(st)
    elif current_page == "论坛管理":
        admin_forum.render(st)
    elif current_page == "个人信息":
        admin_profile.render(st)
