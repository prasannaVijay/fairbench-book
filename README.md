# FAIRBench — Book Companion Code

Companion code for *FAIRBench* (the book). It sits on top of the
[`fairbench-genai`](https://github.com/prasannaVijay/fairbench) library and
provides the runnable, per-chapter examples referenced in the text. Each
chapter lives on its own branch (`ch05`, `ch06`, …); `main` holds only the
shared skeleton.

## Chapter 6 — scenario schema and templates

`ch06/scenario_schema.py` is a validatable schema (a pydantic model plus a JSON
Schema export) for the scenario templates built in Chapter 6. Validate the
worked examples — or your own scenario files — against it:

```bash
pip install pydantic pyyaml
python ch06/validate.py ch06/examples/*.yaml
python ch06/validate.py --schema        # print the JSON Schema
```

- `ch06/examples/` — three templates that validate cleanly: an education dialect
  test, a non-US / non-English (Hindi-first) variant, and a media role-
  representation template with aligned reference-distribution keys and localized
  prompts.
- `ch06/Ch6_code_fixes.md` — the reviewer-driven design checklist for the full
  scenario harness (three-arm proxy protocol, itemized clinical safety checks,
  sample sizes, difficulty-to-CI tiers, and so on).

The schema fixes the surface faults in the book listings (harm_type as a list,
literal block scalars, aligned keys, localized prompts, locale metadata) and
rejects unknown fields so template typos fail loudly at load time.

## Tests

```bash
pip install pytest pydantic pyyaml
pytest -q
```
