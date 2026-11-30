"""共享界面组件：登录/注册页、雷达图、通用小工具。"""
from __future__ import annotations

from datetime import datetime

import plotly.graph_objects as go

from auth import authenticate, login_session
from config import DIMENSIONS
from models import ROLE_ADMIN, ROLE_USER
from services import user_service


def format_dt(value) -> str:
    if isinstance(value, datetime):
        return value.strftime("%Y-%m-%d %H:%M")
    return str(value or "")


def build_radar(scores: dict[str, float]) -> go.Figure:
    """构建五维雷达图（轴 0–100）。"""
    labels = DIMENSIONS
    values = [scores.get(d, 0.0) for d in labels]
    closed_labels = labels + [labels[0]]
    closed_values = values + [values[0]]

    fig = go.Figure(
        go.Scatterpolar(
            r=closed_values,
            theta=closed_labels,
            fill="toself",
            fillcolor="rgba(74, 120, 208, 0.25)",
            line=dict(color="#4A78D0", width=2),
            marker=dict(size=6),
            name="五维得分",
        )
    )
    fig.update_layout(
        polar=dict(
            radialaxis=dict(visible=True, range=[0, 100], tickvals=[0, 20, 40, 60, 80, 100]),
            angularaxis=dict(direction="clockwise"),
        ),
        showlegend=False,
        margin=dict(l=50, r=50, t=30, b=30),
        height=380,
    )
    return fig


def render_auth_page(st) -> None:
    """登录 / 注册 / 管理员登录页。登录成功后写入会话并刷新。"""
    st.markdown("## 🧠 心理测评系统")
    st.caption("心理健康自助测评 · 结果仅供自我了解，不构成心理诊断或医疗建议")

    tab_user, tab_register, tab_admin = st.tabs(["用户登录", "注册账号", "管理员登录"])

    with tab_user:
        with st.form("user_login_form"):
            username = st.text_input("用户名", key="login_user_name")
            password = st.text_input("密码", type="password", key="login_user_pwd")
            submitted = st.form_submit_button("登录", width="stretch")
        if submitted:
            user = authenticate(username, password, ROLE_USER)
            if user:
                login_session(st, user)
                st.rerun()
            else:
                st.error("用户名或密码错误")

    with tab_register:
        with st.form("register_form"):
            r_username = st.text_input("用户名", key="reg_username")
            r_nickname = st.text_input("昵称", key="reg_nickname")
            r_password = st.text_input("密码", type="password", key="reg_pwd")
            r_confirm = st.text_input("确认密码", type="password", key="reg_confirm")
            r_submitted = st.form_submit_button("注册", width="stretch")
        if r_submitted:
            ok, msg = user_service.register(r_username, r_password, r_confirm, r_nickname)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    with tab_admin:
        with st.form("admin_login_form"):
            a_username = st.text_input("管理员账号", key="admin_login_name")
            a_password = st.text_input("密码", type="password", key="admin_login_pwd")
            a_submitted = st.form_submit_button("进入后台", width="stretch")
        if a_submitted:
            user = authenticate(a_username, a_password, ROLE_ADMIN)
            if user:
                login_session(st, user)
                st.rerun()
            else:
                st.error("账号或密码错误，或该账号非管理员")


DISCLAIMER = "本结果仅供自我了解，不构成心理诊断或医疗建议。"
