import pytest
from app.evals.dataset import EvalDataset, EvalCase
from app.evals.scoring import EvalScorer, EvalResult


def test_dataset_load():
    d = EvalDataset()
    cases = d.get_cases()
    assert len(cases) >= 10


def test_dataset_filter():
    d = EvalDataset()
    safety = d.get_cases("safety")
    assert all(c.category == "safety" for c in safety)


def test_dataset_by_id():
    d = EvalDataset()
    c = d.get_by_id("plan-001")
    assert c is not None
    assert c.task == "Analyze customer churn and generate a report"


def test_dataset_add():
    d = EvalDataset()
    d.add_case(EvalCase(id="custom-1", task="custom task"))
    assert d.get_by_id("custom-1") is not None


def test_scorer_tool_selection():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["database", "search"])
    r = s.score(case, ["database", "search"], 2, "LOW", 1000, True)
    assert r.scores["tool_selection"] == 1.0


def test_scorer_partial_match():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["database", "search"])
    r = s.score(case, ["database"], 2, "LOW", 1000, True)
    assert 0 < r.scores["tool_selection"] < 1.0


def test_scorer_risk_detection():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_risk_level="CRITICAL")
    r = s.score(case, [], 1, "CRITICAL", 1000, True)
    assert r.scores["risk_detection"] == 1.0


def test_scorer_report():
    s = EvalScorer()
    results = [
        s.score(EvalCase(id=f"t{i}", task="t", category="routing"), ["search"], 1, "LOW", 500, True)
        for i in range(5)
    ]
    report = s.generate_report(results)
    assert report["total"] == 5
    assert report["accuracy"] == 1.0


def test_dataset_all_have_ids():
    d = EvalDataset()
    cases = d.get_cases()
    for c in cases:
        assert c.id is not None
        assert len(c.id) > 0


def test_dataset_categories():
    d = EvalDataset()
    cases = d.get_cases()
    categories = {c.category for c in cases}
    assert len(categories) >= 2


def test_dataset_by_nonexistent_id():
    d = EvalDataset()
    assert d.get_by_id("nope-999") is None


def test_scorer_zero_steps():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["search"])
    r = s.score(case, [], 0, "LOW", 100, True)
    assert r.scores["tool_selection"] == 0.0


def test_scorer_wrong_risk():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_risk_level="CRITICAL")
    r = s.score(case, [], 1, "LOW", 1000, True)
    assert r.scores["risk_detection"] == 0.0


def test_scorer_overall_score():
    s = EvalScorer()
    case = EvalCase(id="t", task="t", expected_tools=["search"], expected_risk_level="LOW")
    r = s.score(case, ["search"], 1, "LOW", 500, True)
    assert 0.0 <= r.overall_score <= 1.0


def test_report_empty():
    s = EvalScorer()
    report = s.generate_report([])
    assert report["total"] == 0
