"""交互式答题流程 UI 测试：开始测评 -> 逐题作答 -> 提交 -> 结果页。

使用临时库 + Streamlit AppTest。
运行：python tests/test_quiz_ui.py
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
from config import DIMENSIONS  # noqa: E402
from database import get_session  # noqa: E402
from models import Category, Question  # noqa: E402
from services import questionnaire_service, user_service  # noqa: E402
from streamlit.testing.v1 import AppTest  # noqa: E402

APP = os.path.join(PROJECT_ROOT, "app.py")


def _find_button(at, key):
    return [b for b in at.button if b.key == key]


def main():
    seed_data.seed()
    # 发布一套问卷（每维一题）
    s = get_session()
    try:
        cat = s.query(Category).filter(Category.name == "新生适应测评").first()
        cid = cat.category_id
        qs = s.query(Question).all()
    finally:
        s.close()
    one_each = [next(q.question_id for q in qs if q.dimension == d) for d in DIMENSIONS]
    ok, msg = questionnaire_service.publish(cid, one_each)
    assert ok, msg

    # 造用户
    assert user_service.register("u1", "pass123", "pass123", "用户一")[0]
    u = user_service.admin_list_users("u1")[0]

    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["user_id"] = u.user_id
    at.session_state["username"] = u.username
    at.session_state["nickname"] = u.nickname
    at.session_state["role"] = "user"
    at.session_state["user_page"] = "测试测评"
    at.run()
    assert not at.exception, [e.value for e in at.exception]

    # 点击"开始测评"
    start = _find_button(at, f"start_{cid}")
    assert start, "找不到开始测评按钮"
    start[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["assess_stage"] == "quiz", at.session_state

    # 逐题作答（5 题，每维一题）
    n = len(one_each)
    for i in range(n):
        radio = [r for r in at.radio if r.key and r.key.startswith("radio_")]
        assert radio, f"第 {i+1} 题未渲染单选"
        radio[0].set_value(4).run()
        assert not at.exception, [e.value for e in at.exception]
        if i < n - 1:
            _find_button(at, "quiz_next")[0].click().run()
            assert not at.exception, [e.value for e in at.exception]

    # 提交
    _find_button(at, "quiz_submit")[0].click().run()
    assert not at.exception, [e.value for e in at.exception]
    assert at.session_state["assess_stage"] == "result", at.session_state
    # 结果页应包含雷达图与分数（metrics）
    assert len(at.metric) >= 5, "结果页应展示五维分数"
    print("答题交互流程通过：开始 -> 作答 -> 提交 -> 结果页（五维分数已展示）")

    print("=== 答题 UI 测试通过 ===")


if __name__ == "__main__":
    try:
        main()
    finally:
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass
