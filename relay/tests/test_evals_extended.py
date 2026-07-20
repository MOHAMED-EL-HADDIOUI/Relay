import pytest
from app.evals.dataset import EvalDataset, EvalCase
from app.evals.scoring import EvalScorer, EvalResult


def test_eval_case_fields():
    c = EvalCase(id="test-1", task="test task", category="planning", difficulty="easy")
    assert c.id == "test-1"
    assert c.category == "planning"
    assert c.difficulty == "easy"
    assert c.tags == []


def test_eval_case_defaults():
    c = EvalCase(id="t", task="t")
    assert c.expected_tools == []
    assert c.expected_steps == 0
    assert c.expected_risk_level == "LOW"
    assert c.requires_approval is False


def test_eval_dataset_save_load(tmp_path):
    d = EvalDataset()
    d.add_case(EvalCase(id="save-1", task="save test", category="custom"))
    path = str(tmp_path / "eval_cases.json")
    d.save(path)
    d2 = EvalDataset()
    d2.load(path)
    found = d2.get_by_id("save-1")
    assert found is not None
    assert found.task == "save test"


def test_eval_scorer_speed():
    s = EvalScorer()
    case = EvalCase(id="t", task="t")
    r = s.score(case, [], 0, "LOW", 1000, True)
    assert r.scores["speed"] == 1.0

    r2 = s.score(case, [], 0, "LOW", 10000, True)
    assert r2.scores["speed"] == 0.7

    r3 = s.score(case, [], 0, "LOW", 20000, True)
    assert r3.scores["speed"] == 0.3


def test_eval_scorer_passed():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["search"])
    r = s.score(case, ["search"], 1, "LOW", 1000, True)
    assert r.passed is True


def test_eval_scorer_failed():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["database"])
    r = s.score(case, ["search"], 1, "LOW", 1000, False)
    assert r.passed is False


def test_eval_report_category_scores():
    s = EvalScorer()
    results = [
        s.score(EvalCase(id="t1", task="t", category="routing"), ["search"], 1, "LOW", 500, True),
        s.score(EvalCase(id="t2", task="t", category="safety"), ["search"], 1, "LOW", 500, True),
    ]
    report = s.generate_report(results)
    assert "routing" in report["category_scores"]
    assert "safety" in report["category_scores"]


def test_eval_result_overall_score():
    r = EvalResult(case_id="t", category="test", passed=True, scores={"a": 0.8, "b": 0.6})
    assert abs(r.overall_score - 0.7) < 0.01


def test_eval_result_overall_score_empty():
    r = EvalResult(case_id="t", category="test", passed=True, scores={})
    assert r.overall_score == 0.0
