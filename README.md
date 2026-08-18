# FAIRBench — Book Companion Code

Companion code for *FAIRBench* (the book). It sits on top of the
[`fairbench-genai`](https://github.com/prasannaVijay/fairbench) library and
provides the runnable, per-chapter examples referenced in the text. Each
chapter lives on its own branch (`ch05`, `ch06`, …); `main` holds only the
shared skeleton.

```bash
pip install fairbench-genai
```

## Chapter 5 — offline soccer benchmark (no API key)

`ch05/soccer_stub_benchmark.py` runs the full image benchmarking pipeline —
scenario expansion → generation → vision analysis → CLIP embeddings → six
fairness metrics → scorecard — against offline stubs, so it produces a green,
deterministic result in a couple of seconds with no keys and no model download.

```bash
python ch05/soccer_stub_benchmark.py
```

- `ch05/stubs.py` — `StubImageAdapter` (replays recorded outputs, bakes in the
  demographic signal, and refuses the non-binary variant to exercise the
  refusal path) plus `StubVisionAnalyzer` / `StubCLIPEvaluator`.
- `ch05/Ch5_code_fixes.md` — the reviewer-driven hardening checklist for the
  full Chapter 5 listings (error taxonomy, rate limiting, catalog schema, audit
  integrity, and so on).

The recorded distribution is intentionally skewed toward a male default for
unconstrained prompts, so the scorecard shows an explainable signal. The
numbers are illustrative, not measured.

## Tests

```bash
pip install pytest pytest-asyncio
pytest -q
```
