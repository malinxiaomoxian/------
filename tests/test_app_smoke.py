"""Streamlit 页面无头渲染冒烟测试（使用临时库，逐页运行 app.py 检查无异常）。

运行：python tests/test_app_smoke.py
"""
import os
import sys
import tempfile

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PROJECT_ROOT)

_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name.replace(os.sep, '/')}"

import seed_data  # noqa: E402
from services import user_service  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = os.path.join(PROJECT_ROOT, "app.py")


def _run(**session):
    at = AppTest.from_file(APP, default_timeout=30)
    for k, v in session.items():
        at.session_state[k] = v
    at.run()
    return at


def _assert_ok(at, label):
    assert not at.exception, f"{label} 渲染异常: {[e.value for e in at.exception]}"
    print(f"  ✓ {label}")


def main():
    seed_data.seed()  # 建表 + 题库 + admin + 分类

    # 1) 未登录 -> 认证页
    at = _run()
    _assert_ok(at, "未登录认证页")

    # 2) 管理员各页面
    admin = user_service.admin_list_users("admin")[0]
    admin_sess = {"user_id": admin.user_id, "username": admin.username,
                  "nickname": admin.nickname, "role": "admin"}
    for page in ["用户管理", "分类管理", "题库管理", "组卷发布", "测评信息", "论坛管理", "个人信息"]:
        sess = dict(admin_sess)
        sess["admin_page"] = page
        at = _run(**sess)
        _assert_ok(at, f"管理员页 - {page}")

    # 3) 用户各页面
    ok, msg = user_service.register("tester", "pass123", "pass123", "测试员")
    assert ok, msg
    tester = user_service.admin_list_users("tester")[0]
    user_sess = {"user_id": tester.user_id, "username": tester.username,
                 "nickname": tester.nickname, "role": "user"}
    for page in ["首页", "匿名树洞", "个人信息"]:
        sess = dict(user_sess)
        sess["user_page"] = page
        at = _run(**sess)
        _assert_ok(at, f"用户页 - {page}")

    # 测试测评页（无进行中测评 -> 分类列表）
    sess = dict(user_sess)
    sess["user_page"] = "测试测评"
    at = _run(**sess)
    _assert_ok(at, "用户页 - 测试测评(分类列表)")

    print("\n=== 页面冒烟测试全部通过 ===")


if __name__ == "__main__":
    try:
        main()
    finally:
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass
