# ThemeLens: instructions for AI coding agents
- Python 3.11+, FastAPI backend, one static HTML frontend. No JS build step.
- All model calls live in app/coder.py. Never call the API from main.py.
- Every LLM output is untrusted: parse, validate against the codebook, handle skipped rows.
- Add or update a test in tests/ for every behavior change. Tests must run offline (use FakeClient).
- Run `pytest -q` before declaring anything done. Small diffs; explain *why* in commit messages.
