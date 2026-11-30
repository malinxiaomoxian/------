"""最小验证：五维计分算例（需求表 5-1 / 验收 R-01）。

运行：python tests/test_scoring.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.assessment_service import compute_dimension_score, compute_scores  # noqa: E402


def test_r01_example():
    values = {
        "情绪状态": [2, 4, 5],
        "压力应对": [3, 4],
        "自我认知": [1, 3],
        "人际支持": [4],
        "生活适应": [5, 5],
    }
    scores = compute_scores(values)
    assert scores["情绪状态"] == 66.7, scores
    assert scores["压力应对"] == 62.5, scores
    assert scores["自我认知"] == 25.0, scores
    assert scores["人际支持"] == 75.0, scores
    assert scores["生活适应"] == 100.0, scores
    # 不应包含总分字段
    assert "总分" not in scores and "total" not in scores
    print("R-01 通过：", scores)


def test_bounds():
    assert compute_dimension_score([1, 1, 1]) == 0.0
    assert compute_dimension_score([5, 5, 5]) == 100.0
    assert compute_dimension_score([]) == 0.0
    print("边界用例通过：全 1=0.0，全 5=100.0，空=0.0")


if __name__ == "__main__":
    test_r01_example()
    test_bounds()
    print("全部计分测试通过。")
