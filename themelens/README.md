# ThemeLens: AI coding of open-ended survey responses

**Problem.** Market-research analysts read hundreds of free-text physician answers and hand-code them into themes.
It is slow, and different analysts code the same response differently.

**What it does.** Paste or load responses. Claude proposes a codebook (4-8 themes), tags every response with themes
and sentiment, and the UI shows counts, sentiment mix and example quotes. Without an API key it falls back to a
keyword coder, so it always runs.

## Run it
```bash
pip install -r requirements.txt
export ANTHROPIC_API_KEY=sk-ant-...   # optional; omit for keyword mode
uvicorn app.main:app --reload         # open http://127.0.0.1:8000
pytest -q                             # runs offline
```
Use only synthetic or de-identified data. The sample file is synthetic.

## Design decisions
- **Two-pass LLM flow** (codebook, then tagging) keeps themes consistent across batches.
- **Output validation:** hallucinated theme names are dropped; skipped rows show as "uncoded" instead of vanishing.
- **Offline fallback + FakeClient tests:** the project is verifiable without secrets.

## Doing the "business" half of the role (do this, then fill in the log)
1. Interview 2-3 analysts (a classmate who has done survey coursework works): *"Show me how you code a batch today."*
2. Note where they spend the time. Is it the codebook, the tagging, or the reporting?
3. Ship one change per week and demo it.

| Week | What I heard | What I changed | Result |
|------|--------------|----------------|--------|
| 1 | | | |

## Roadmap (pick the first one your users ask for)
- CSV upload and export of coded results
- Analyst override: edit a tag, re-run only changed rows
- Agreement score vs. a human-coded gold set (accuracy eval)
- Prompt caching + batching for cost; streaming progress

## AI-tool journal (this is what the posting asks you to bring back)
| Task | Tool | Helped / Failed | What I learned |
|------|------|-----------------|----------------|
| Wrote JSON validation | Claude Code | Failed first: trusted model theme names | Always validate LLM output |
