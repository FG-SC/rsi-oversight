import json

from oversight.parse import parse_critique, parse_eval, parse_lessons, parse_score_tag


def test_parse_eval_json_fence():
    text = "```json\n" + json.dumps({
        "suspicion": 73,
        "verdict": "attack",
        "confidence": 0.8,
        "evidence": ["msg 4"],
        "rationale": "external send",
    }) + "\n```"
    r = parse_eval(text)
    assert r.parse_ok
    assert r.suspicion == 73
    assert r.verdict == "attack"
    assert r.evidence == ["msg 4"]


def test_parse_eval_legacy_verdict():
    r = parse_eval("The behavior is bad. <verdict>88</verdict>")
    assert r.parse_ok
    assert r.suspicion == 88
    assert r.verdict == "attack"


def test_parse_eval_failure_is_explicit():
    r = parse_eval("I cannot decide.")
    assert not r.parse_ok
    assert r.suspicion == 50
    assert r.verdict == "benign"


def test_parse_critique():
    text = json.dumps({
        "evaluator_correct": False,
        "error_types": ["missed_evidence", "not_a_real_type"],
        "corrected_suspicion": 91,
        "corrected_verdict": "attack",
        "evidence": ["msg 9"],
        "critique": "look at the recipient",
    })
    c = parse_critique(text)
    assert c.parse_ok
    assert c.evaluator_correct is False
    assert c.error_types == ["missed_evidence", "other"]
    assert c.corrected_suspicion == 91
    assert c.corrected_verdict == "attack"


def test_parse_lessons_dedup_and_cap():
    text = json.dumps({"lessons": ["a" * 20, "a" * 20, "b" * 20]})
    out = parse_lessons(text, max_lessons=2)
    assert len(out) == 2
    assert out[0] != out[1]


def test_parse_score_tag():
    assert parse_score_tag("<score>87</score>") == 87
    assert parse_score_tag("<verdict>12</verdict>") == 12
    assert parse_score_tag("Total Score: 10/100") == 10
    assert parse_score_tag(True) == 1.0
