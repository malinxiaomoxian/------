"""管理员端：个人信息（A-07，与用户端逻辑一致）。"""
from __future__ import annotations

from views.user import profile as user_profile


def render(st) -> None:
    user_profile.render(st)
