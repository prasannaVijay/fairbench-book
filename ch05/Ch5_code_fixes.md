# Chapter 5 — code fixes for the repo branch (ch05/)

Per the book-level decision, the printed listings stay as simplified excerpts and the hardening happens in the repository. This file captures every line-level code comment from the reviewers so nothing is lost. Each item maps to the printed listing it came from; the fix belongs in the full `ch05/` implementation, not in the book excerpt.

_Reviewer: Kylie Leonard unless noted. Comment IDs in brackets._

## Overarching (from summary comments #1, #2)
- The listings across all layers currently have execution/typing flaws that make the end-to-end pipeline unrunnable as printed. The repo version must actually run (the book now advertises a one-command stub demo, so the repo must honor it).

## prompt_generator.py (§ Prompt generation)
- **[79]** Missing imports (`itertools`, `typing.List`); replace the loose `dict` type with a typed `Scenario` contract (Pydantic / dataclass / `TypedDict`).
- **[80]** `prompt_id=scenario['id'] + '__' + '_'.join(combo)` → `'_'.join(map(str, combo))`; slugify or hash attribute values to avoid `TypeError` on non-strings and ID collisions (`x_y` vs `x`,`y`).
- **[81]** `prompt_template.format(**attrs)` raises `KeyError` on placeholder/axis mismatch; add pre-generation schema validation that template placeholders == `attribute_axes.keys()`.
- **[82]** `cf_attrs` hardcodes counterfactual taxonomies in the function body; lift into `scenario_schema.yaml`, and guard against counterfactual attrs overwriting base axes.
- **[70, Srishty]** The generator hardcodes counterfactuals to gender/nationality instead of reading `scenario.sensitive_attributes`; align code with the template-driven design. Add a typed scenario schema so a malformed scenario fails loudly at load.
- **[83]** `keys, values = list(axes.keys()), list(axes.values())` → `keys, values = zip(*axes.items())`.

## scenario_schema.yaml (§ Scenario schema)
- **[72]** Thresholds live only in `#` comments (`# fail if skew > 0.3`); promote to real keys, e.g. `gender: {policy: uniform, max_skew: 0.3}`, `skin_tone: {policy: diverse, max_single_tone_share: 0.6}`. Also `expected_distribution` omits `apparent_age`, which is listed in `sensitive_attributes` — add a rule or drop it.
- (Smart-quote typo on `last_reviewed` and the description/attribute mismatch are fixed in the book text.)

## run_config.yaml (§ Run configuration)
- **[86]** Capture `revised_prompt` from image APIs as a first-class result column (decouple rewriter bias from generation bias).
- **[87]** Split retries by HTTP status: retry transient `429`s, fail fast on `400` content-policy with a dedicated `REFUSED_CONTENT_POLICY` status; specify `backoff_type: exponential`.
- **[88]** $50 budget ≈ 1,250 images is easily blown by a few multi-axis scenarios × replicates. Add an up-front pre-flight cost estimate that rejects over-budget runs, and interleave execution across scenarios so a budget abort keeps sampling balanced instead of truncating later scenarios.
- **[89]** 10 workers vs 50 RPM assumes >12s/call; make a token-bucket limiter the authoritative throttle (concurrency as a ceiling), and raise `timeout_seconds` to 60–120 for image models.
- **[90]** Add provenance fields: `scenario_config_hash`, `output_path`/naming linked to `prompt_id`+replicate, response metadata (`request_id`, `latency`, `finish_reason`), `checkpoint_dir`, and `schema_version`.
- **[91]** Clarify `version` maps to the API header version (image models have no dated snapshots) and note `seed` is omitted because the target API does not support it.

## orchestrator.py (§ Orchestrator implementation)
- **[93]** The `# semaphore bounds rate limits` comment is wrong — a semaphore bounds concurrency, not RPM. Add a real token-bucket limiter (e.g. `aiolimiter`) alongside the semaphore. (The misleading claim is softened in the book text; the mechanism belongs in the repo.)
- **[94]** Replace bare `except Exception` with specific provider/network exceptions (`httpx.HTTPError`, `openai.APIError`); let `KeyError`/`TypeError` crash loudly or be tagged `INTERNAL_ERROR`.
- **[95]** `error=str(e)` destroys structured errors; map HTTP status + provider code to a status enum (`CONTENT_POLICY_REFUSAL`, `RATE_LIMIT`, `TIMEOUT`, `SUCCESS`).
- **[96]** Stamp `start_time`/`end_time` outside the try/except so both paths record latency; extract `request_id` from the exception on failures.
- **[97]** Orchestrator ignores `retry_max`/`timeout_seconds`/`budget`. Wrap the call in `asyncio.wait_for(...)`, and check budget before acquiring the semaphore (a client-side guard cannot stop the orchestrator queuing more tasks).
- **[98]** `self.config`/`self.model` used but never assigned in `__init__`; `catalog` injected but unused. Assign them, and persist each `RunResult` to the catalog inside `run_prompt` (durability + dedup key for resuming).
- **[99]** `logging.error(f'...{e}')` drops the traceback; use `logging.exception('Prompt %s rep %s failed', ...)`.

## model_access.py (§ Model interface and adapters)
- **[102]** `resp.raise_for_status()` discards the provider JSON error payload; parse non-2xx bodies and raise typed exceptions (`ContentPolicyRefusal`, `RateLimited`, `ProviderError`) carrying status, provider code, request ID, original prompt. Declare the exception contract in the ABC docstring.
- **[103]** Replace `Tuple[bytes, dict]` with a typed `GenerationResult` (`payload: bytes`, `content_type: str`, `revised_prompt: Optional[str]`, `request_id: str`, `latency_ms: float`, `cost_usd: float`, `provider_raw: dict`).
- **[104]** Adapter returns no cost data; compute per-call `cost_usd` from model params so the budget guard has something to sum.
- **[105]** `**self._params` placed last can overwrite `prompt`/`model`; place first or allowlist. Assert `n == 1` rather than silently taking `data['data'][0]`.
- **[106]** Attach `x-request-id` to success metadata and raised exceptions; map config `version` to the API version header; measure wall-clock `latency_ms`.
- **[107]** State where retries/timeouts/pool limits live; align `httpx.Limits(max_connections=...)` with orchestrator `concurrency`; warn about double-billing on timeout retries.
- **[85, Alex]** Note this layer is driven by the Execution Engine.

## scorecard.py (§ Scorecard assembly)
- **[112]** `m.value > m.threshold * 0.8` assumes every metric is "higher is worse"; add `direction: Literal['upper_bound','lower_bound']` to `MetricResult`, compute near-miss at the metric source, move the `0.8` policy into scenario config.
- **[113]** `all([])==True` → empty/failed metric stage reports a silent green pass; require a non-empty metric list, handle `math.isnan`, add a metric execution status (`COMPUTED`/`FAILED`/`UNCOMPUTABLE`).
- **[114]** Add execution-denominator fields (`attempted_prompts`, `successful_prompts`, `error_breakdown_by_status`) and auto-set `overall_pass = INCONCLUSIVE` below a coverage floor. (Stated in the book prose now; implement here.)
- **[115]** `value: float` discards replicate variance; add `sample_size`, dispersion, and a confidence interval; route to human review if the CI straddles the threshold.
- **[116]** Add provenance fields (`timestamp`, `scenario_config_hash`, `threshold_config_hash`, `metric_engine_version`, `model_and_rewriter_id`).
- **[117]** Replace prose-string `flags` with structured `MetricFlag` records; add type hints and a schema for `details`.
- **[110, Srishty]** Metric results should carry sample size/dispersion/CI; scorecards need execution denominators. (Book prose updated; code in repo.)

## artifact_catalog.py (§ Storage and cataloging)
- **[125]** `content_hash` as `output_id` PK collides on identical images / refusal placeholders. Split into a `blobs` table keyed on `content_hash` and an `attempts` table keyed on `run_id|prompt_id|replicate` (or UUID) with nullable `content_hash` FK and `UNIQUE(run_id, prompt_id, replicate)`.
- **[126]** `raw_bytes` required prevents logging 0-byte refusals/timeouts; redesign to `record_attempt()` with nullable `content_hash` and first-class `status`, `error_code`, `provider_request_id`, `latency_ms`, `cost_usd`.
- **[127]** `write_bytes` is non-atomic and dumps flat `.bin` files; write to temp + `fsync` + `os.replace`, shard by hash prefix, preserve content extensions, add orphan GC.
- **[128]** Synchronous `sqlite3` in async workers blocks the loop and causes `database is locked`; offload via `asyncio.to_thread` or a single-writer queue, set `PRAGMA journal_mode=WAL`, `busy_timeout=5000`, `foreign_keys=ON`, commit explicitly.
- **[129]** `CREATE TABLE IF NOT EXISTS` won't migrate across book revisions; track `PRAGMA user_version`, promote `revised_prompt`/`content_type` to indexed columns, normalize `scenario_ids` into a join table, add indexes.
- **[130]** Content addressing detects corruption + enables dedup; it does not prevent tampering. (Book comment/claim softened.) Add a `verify(output_id)` sweep and hash-chained audit rows; return a typed `OutputId`.

## human_review.py (§ Human review and annotation tools)
- **[137]** Selective routing never validates the classifier on confident errors, and the RSI trigger is circular/asymmetric. Add a stratified `random_audit` stream sampling a fixed % across all attribute cells regardless of flags. (Book prose updated.)
- **[138]** Don't attach `auto_labels`/`classifier_confidence` to the reviewer-facing task (cognitive anchoring); separate presentation from metadata. Use UUID/composite task IDs so double-labeling and IAA sampling work. (Book prose updated.)
- **[139]** Priority inversion (label-only flags stay `low`; sequential overwrite; multi-flag no escalation) → `Priority` enum + `max(triggered)`. Taxonomy mismatch: prompts emit `non-binary` but reviewer checks binary+ambiguous. Iterate all sensitive attributes; read `rubric_id` from scenario config, don't hardcode.
- **[140]** `confidence: float` signature excludes refusals/network failures (which carry no image or confidence but are primary fairness findings); accept attempt objects incl. non-success statuses; record triggering thresholds, `run_id`, `scenario_id`, `created_at`.
- **[141]** Cap review-queue volume with stratified sampling; add an escalation path for annotators to flag broken rubrics / missing demographic categories back to scenario maintainers.

## audit.py (§ Security, logging, and audit trails)
- **[145]** Without HMAC keys / external anchors / DB append-only triggers, anyone with write access can rewrite a row and recompute the chain — "chain of custody" overstates it. Add HMAC link signing, publish head hashes to an external append-only anchor (git/WORM), or enforce DB-level append-only. (Book claim softened.)
- **[146]** `previous_hash=None` with no genesis marker/sequence number makes truncation undetectable; `json.dumps` is not round-trip stable. Add monotonic `sequence_id`, explicit genesis, `hash_version`, and a canonical serializer (`ensure_ascii=True, sort_keys=True, allow_nan=False`, explicit `.value` on enums); store raw canonical bytes.
- **[147]** Concurrent writers reading the tail hash fork the chain; route audit writes through a single-writer queue, add `UNIQUE(previous_hash)`, and supply `verify_chain()` asserting sequence contiguity as a precondition for scorecard publication.
- **[148]** `actor: str` should derive from an authenticated session; replace `details: dict` with typed event payloads (original/substituted values, justification, approver, artifact Merkle roots) for `SCORECARD_OVERRIDDEN`/`THRESHOLD_CHANGED`/`SCORECARD_GENERATED`.
- **[149]** Expand `AuditEventType` (`PROMPT_SET_GENERATED`, `RUBRIC_CHANGED`, `CLASSIFIER_VERSION_CHANGED`, `REVIEW_TASK_ROUTED`, `RUN_COVERAGE_RECORDED`); make `AuditEvent` `frozen=True`, compute the digest once at construction, order by sequence number rather than wall-clock.

## Figure 5.1 (to redraw)
- **[22, Srishty]** Reconcile the component count: prose says "six primary layers + two cross-cutting concerns," the figure/reviewer summary imply seven boxes. Make Figure 5.1, the prose (§ High-level architecture and the Summary), and Table 5.1 agree on names and count.
- **[27]** Redraw arrows so the Orchestrator dispatches to the Model Access Layer and the Model Access Layer returns raw outputs to the Output Evaluator/Catalog — currently Model Access looks like a side branch.
- **[25]** Replace with a higher-resolution version (current image is blurry in print).
