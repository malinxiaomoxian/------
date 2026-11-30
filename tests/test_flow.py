"""端到端业务流程集成测试（使用临时 SQLite，不影响开发库）。

运行：python tests/test_flow.py
"""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 必须在导入 database/config 之前设置临时数据库
_tmp = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp.name.replace(os.sep, '/')}"

from auth import authenticate, hash_password  # noqa: E402
from config import DIMENSIONS  # noqa: E402
from database import get_session, init_db  # noqa: E402
from models import Category, Question, ROLE_ADMIN, ROLE_USER, User  # noqa: E402
from services import (  # noqa: E402
    assessment_service,
    category_service,
    forum_service,
    questionnaire_service,
    user_service,
)


def _seed():
    init_db()
    s = get_session()
    try:
        s.add(User(username="admin", password_hash=hash_password("admin123"),
                   nickname="管理员", role=ROLE_ADMIN))
        # 每维 2 题
        for dim in DIMENSIONS:
            for i in range(2):
                s.add(Question(dimension=dim, stem=f"{dim}题目{i + 1}"))
        s.add(Category(name="测试分类A"))
        s.add(Category(name="测试分类B"))
        s.commit()
    finally:
        s.close()


def test_all():
    _seed()

    # 1) 注册 + 登录
    ok, msg = user_service.register("alice", "secret1", "secret1", "爱丽丝")
    assert ok, msg
    assert user_service.register("alice", "secret1", "secret1", "重复")[0] is False
    user = authenticate("alice", "secret1", ROLE_USER)
    assert user is not None
    assert authenticate("alice", "wrong", ROLE_USER) is None
    print("注册/登录 OK")
    uid = user.user_id

    # 2) 管理员登录（角色隔离）
    admin = authenticate("admin", "admin123", ROLE_ADMIN)
    assert admin is not None
    assert authenticate("alice", "secret1", ROLE_ADMIN) is None  # 普通用户不能进后台
    print("角色隔离 OK")

    # 3) 组卷发布：缺维应失败
    s = get_session()
    try:
        cat = s.query(Category).filter(Category.name == "测试分类A").first()
        cid = cat.category_id
        qs = s.query(Question).all()
    finally:
        s.close()
    partial = [q.question_id for q in qs if q.dimension == "情绪状态"]
    ok, msg = questionnaire_service.publish(cid, partial)
    assert not ok, "缺维应当拒绝发布"
    print("组卷缺维拒绝 OK:", msg)

    # 4) 五维各一题发布成功
    one_each = [next(q.question_id for q in qs if q.dimension == d) for d in DIMENSIONS]
    ok, msg = questionnaire_service.publish(cid, one_each)
    assert ok, msg
    view = questionnaire_service.get_questionnaire_view(cid)
    assert view and len(view["items"]) == 5
    print("组卷发布 OK")

    # 5) 提交测评（用表 5-1 之外的自选答案，验证计分与快照）
    answers = {}
    for it in view["items"]:
        answers[it["question_id"]] = 5  # 全 5 -> 每维 100.0
    ok, msg, rid = assessment_service.submit_assessment(
        uid, cid, view["questionnaire_id"], view["items"], answers
    )
    assert ok, msg
    detail = assessment_service.get_result_detail(rid, user_id=uid)
    assert detail is not None
    assert all(detail["scores"][d] == 100.0 for d in DIMENSIONS), detail["scores"]
    assert detail["suggestions"] is None  # AI 未配置，降级
    print("提交测评 + 计分快照 + AI 降级 OK")

    # 6) 权限：他人不可查看
    assert assessment_service.get_result_detail(rid, user_id=999) is None
    print("结果权限隔离 OK")

    # 7) 论坛：发帖、评论、两级回复、三级拒绝
    ok, _ = forum_service.create_post(uid, "这是一条测试帖子")
    assert ok
    posts = forum_service.list_posts()
    pid = posts[0]["post_id"]
    ok, _ = forum_service.add_comment(uid, pid, "一级评论")
    assert ok
    detail_post = forum_service.get_post(pid)
    top = detail_post["comments"][0]
    ok, _ = forum_service.add_comment(uid, pid, "二级回复", parent_comment_id=top["comment_id"])
    assert ok
    # 三级回复应被拒绝：回复一条二级回复
    detail_post = forum_service.get_post(pid)
    reply = detail_post["comments"][0]["replies"][0]
    ok, msg = forum_service.add_comment(uid, pid, "三级回复", parent_comment_id=reply["comment_id"])
    assert not ok, "三级回复应被拒绝"
    print("树洞两级回复 OK:", msg)
    # 超长拒绝
    assert not forum_service.create_post(uid, "x" * 1001)[0]
    print("内容长度校验 OK")

    # 8) 分类删除规则：有问卷 -> 拒绝；下架后仍有历史记录 -> 拒绝
    ok, msg = category_service.delete_category(cid)
    assert not ok, "有已发布问卷应拒绝删除"
    print("删除分类(有问卷)拒绝 OK:", msg)

    ok, msg = questionnaire_service.unpublish(cid)
    assert ok, msg
    assert questionnaire_service.get_questionnaire_view(cid) is None
    # 历史结果仍在，且问卷字段被置空
    detail2 = assessment_service.get_result_detail(rid)
    assert detail2 is not None and detail2["scores"] == detail["scores"], "下架不应影响历史分数"
    print("下架问卷，历史结果保留 OK")

    ok, msg = category_service.delete_category(cid)
    assert not ok, "存在历史测评记录应拒绝删除"
    print("删除分类(有历史记录)拒绝 OK:", msg)

    # 9) 删除用户级联
    ok, msg = user_service.admin_delete_user(uid)
    assert ok, msg
    assert user_service.get_user(uid) is None
    # 结果、帖子被级联删除
    assert assessment_service.get_result_detail(rid) is None
    assert forum_service.list_posts() == []
    print("删除用户级联 OK")

    print("\n=== 全部集成测试通过 ===")


if __name__ == "__main__":
    try:
        test_all()
    finally:
        try:
            os.unlink(_tmp.name)
        except OSError:
            pass
