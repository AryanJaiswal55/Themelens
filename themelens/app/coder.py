"""Theme coding for open-ended survey responses.

Two modes:
  - "llm": Claude builds a codebook, then tags every response against it.
  - "keyword": offline fallback so the app and tests run without an API key.
"""
import json
import os
import re
from collections import Counter

MODEL = os.getenv("THEMELENS_MODEL", "claude-sonnet-4-6")
BATCH_SIZE = 25
SAMPLE_FOR_CODEBOOK = 60

FALLBACK_CODEBOOK = {
    "Cost & coverage": ["cost", "price", "copay", "insurance", "coverage", "afford"],
    "Side effects": ["nausea", "side effect", "dizz", "headache", "adverse"],
    "Efficacy": ["works", "effective", "results", "improve", "control"],
    "Ease of use": ["easy", "convenient", "once daily", "dosing", "simple"],
    "Access & support": ["sample", "rep ", "access", "wait", "support"],
}
POSITIVE = {"great", "love", "effective", "easy", "improve", "good", "works", "helpful"}
NEGATIVE = {"hard", "expensive", "nausea", "dizz", "wait", "denied", "poor", "worse", "slow"}


def get_client():
    """Return an Anthropic client, or None when no API key is configured."""
    if not os.getenv("ANTHROPIC_API_KEY"):
        return None
    import anthropic
    return anthropic.Anthropic()


def parse_json(text: str):
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    return json.loads(text)


def ask_json(client, system: str, user: str):
    """Call the model and parse JSON, retrying once on malformed output."""
    for _ in range(2):
        msg = client.messages.create(
            model=MODEL, max_tokens=3000, system=system,
            messages=[{"role": "user", "content": user}],
        )
        try:
            return parse_json(msg.content[0].text)
        except (json.JSONDecodeError, IndexError):
            continue
    raise ValueError("Model did not return valid JSON after 2 attempts")


def build_codebook(client, responses, question):
    sample = responses[:SAMPLE_FOR_CODEBOOK]
    system = ("You are a market-research analyst. Propose 4-8 mutually distinct themes "
              'for the responses. Reply ONLY with JSON: [{"name": str, "definition": str}].')
    user = f"Survey question: {question}\n\nResponses:\n" + "\n".join(f"- {r}" for r in sample)
    book = ask_json(client, system, user)
    return [{"name": b["name"], "definition": b.get("definition", "")} for b in book]


def assign_batch(client, codebook, batch, start):
    """Tag one batch. Returns {index: (themes, sentiment)} with names validated."""
    names = {c["name"] for c in codebook}
    system = ("Tag each response with zero or more themes from the codebook and a sentiment "
              "(positive|neutral|negative). Use ONLY theme names from the codebook. Reply ONLY with "
              'JSON: [{"id": int, "themes": [str], "sentiment": str}].')
    user = (f"Codebook: {json.dumps(codebook)}\n\nResponses:\n"
            + "\n".join(f"{start + i}: {r}" for i, r in enumerate(batch)))
    out = {}
    for row in ask_json(client, system, user):
        themes = [t for t in row.get("themes", []) if t in names]
        sentiment = row.get("sentiment") if row.get("sentiment") in ("positive", "neutral", "negative") else "neutral"
        out[int(row["id"])] = (themes, sentiment)
    return out


def keyword_tag(response):
    low = response.lower() + " "
    themes = [n for n, kws in FALLBACK_CODEBOOK.items() if any(k in low for k in kws)]
    words = set(re.findall(r"[a-z]+", low))
    score = len(words & POSITIVE) - len(words & NEGATIVE)
    return themes, "positive" if score > 0 else "negative" if score < 0 else "neutral"


def summarize(codebook, responses, tags):
    """Aggregate per-response tags into theme counts, sentiment mix and example quotes."""
    total = len(responses)
    themes = []
    for c in codebook:
        idx = [i for i, (t, _) in tags.items() if c["name"] in t]
        mix = Counter(tags[i][1] for i in idx)
        themes.append({
            "name": c["name"], "definition": c.get("definition", ""),
            "count": len(idx), "pct": round(100 * len(idx) / total, 1) if total else 0,
            "sentiment": dict(mix), "quotes": [responses[i] for i in idx[:3]],
        })
    themes.sort(key=lambda t: t["count"], reverse=True)
    uncoded = [responses[i] for i, (t, _) in tags.items() if not t]
    return {"total": total, "themes": themes, "uncoded": uncoded}


def analyze(responses, question="", client="auto"):
    responses = [r.strip() for r in responses if r and r.strip()]
    if not responses:
        raise ValueError("No responses provided")
    client = get_client() if client == "auto" else client
    if client is None:
        codebook = [{"name": n, "definition": "keywords: " + ", ".join(k)} for n, k in FALLBACK_CODEBOOK.items()]
        tags = {i: keyword_tag(r) for i, r in enumerate(responses)}
        return {"mode": "keyword", **summarize(codebook, responses, tags)}
    codebook = build_codebook(client, responses, question)
    tags = {}
    for start in range(0, len(responses), BATCH_SIZE):
        tags.update(assign_batch(client, codebook, responses[start:start + BATCH_SIZE], start))
    for i in range(len(responses)):          # model skipped a row: keep it visible as uncoded
        tags.setdefault(i, ([], "neutral"))
    return {"mode": "llm", **summarize(codebook, responses, tags)}
