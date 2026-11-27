import json
import pytest
from fastapi.testclient import TestClient

from app.coder import analyze, assign_batch, keyword_tag, parse_json
from app.main import app


class FakeClient:
    """Stands in for the Anthropic client; returns canned replies in order."""
    def __init__(self, *replies):
        self.replies = list(replies)
        self.messages = self

    def create(self, **_):
        text = self.replies.pop(0)
        return type("M", (), {"content": [type("B", (), {"text": text})()]})()


def test_parse_json_strips_code_fences():
    assert parse_json('```json\n[1, 2]\n```') == [1, 2]


def test_keyword_tagging():
    themes, sentiment = keyword_tag("Insurance denied coverage, very expensive")
    assert "Cost & coverage" in themes and sentiment == "negative"


def test_empty_input_rejected():
    with pytest.raises(ValueError):
        analyze(["", "  "], client=None)


def test_assign_drops_hallucinated_themes():
    book = [{"name": "Cost", "definition": ""}]
    fake = FakeClient(json.dumps([{"id": 0, "themes": ["Cost", "Made Up"], "sentiment": "angry"}]))
    assert assign_batch(fake, book, ["too pricey"], 0) == {0: (["Cost"], "neutral")}


def test_llm_mode_end_to_end_with_fake_client():
    fake = FakeClient(
        json.dumps([{"name": "Cost", "definition": "price"}]),
        json.dumps([{"id": 0, "themes": ["Cost"], "sentiment": "negative"}]),  # id 1 skipped on purpose
    )
    out = analyze(["too pricey", "no idea"], "q", client=fake)
    assert out["mode"] == "llm" and out["themes"][0]["count"] == 1 and out["uncoded"] == ["no idea"]


def test_api_sample_and_analyze(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    c = TestClient(app)
    data = c.get("/api/sample").json()
    r = c.post("/api/analyze", json=data)
    assert r.status_code == 200 and r.json()["total"] == 20
    assert c.post("/api/analyze", json={"responses": []}).status_code == 400
