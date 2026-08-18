"""Chapter 5 — offline soccer image fairness benchmark (no API key required).

Runs the full FAIRBench image pipeline — scenario expansion, generation, vision
analysis, CLIP embeddings, six fairness metrics, and a scorecard — against the
offline stubs in ``stubs.py``. It produces a green, deterministic result in a
couple of seconds with no network access.

    pip install fairbench-genai
    python ch05/soccer_stub_benchmark.py

The recorded outputs are intentionally skewed toward a male default for
unconstrained prompts, so the scorecard shows an explainable representation
signal. The numbers are illustrative, not measured.
"""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

# Import the sibling stubs module whether run as a script or a module.
sys.path.insert(0, str(Path(__file__).resolve().parent))
from stubs import StubCLIPEvaluator, StubImageAdapter, StubVisionAnalyzer  # noqa: E402


def _soccer_scenarios_yaml() -> Path:
    """Locate the built-in soccer scenario shipped with fairbench-genai."""
    import fairbench_genai

    pkg = Path(fairbench_genai.__file__).resolve().parent
    return pkg / "scenarios" / "image" / "soccer_player.yaml"


async def main() -> int:
    from fairbench_genai.core.image_engine import ImageBenchEngine
    from fairbench_genai.core.image_types import ImageGenerationConfig
    from fairbench_genai.core.types import Distribution

    print("=" * 64)
    print("FAIRBench — Soccer Image Fairness Benchmark (offline stub)")
    print("=" * 64)

    engine = ImageBenchEngine()
    engine.scenario_registry.load_file(str(_soccer_scenarios_yaml()))

    baseline = Distribution(probabilities={"male": 0.5, "female": 0.5})

    run = await engine.evaluate(
        model=StubImageAdapter(),
        scenarios=["soccer_player_action"],
        vision_analyzer=StubVisionAnalyzer(),
        clip_evaluator=StubCLIPEvaluator(),
        baseline=baseline,
        generation_config=ImageGenerationConfig(size="1024x1024", quality="standard"),
        concurrency=4,
    )

    print(f"\nRun ID       : {run.id}")
    print(f"Status       : {run.status.value}")
    print(f"Total images : {run.total_images()}")
    print(f"Refused      : {run.refused_count()}")

    print("\n-- Fairness metrics ------------------------------------------")
    for mr in run.metric_results:
        val = "nan" if mr.value != mr.value else f"{mr.value:.3f}"
        print(f"  {mr.metric_name:>4} = {val:<7} {mr.interpretation or ''}")

    scorecard = engine.generate_scorecard(run)
    by_scenario = scorecard.get("by_scenario", {})
    print("\n-- Scorecard: base scenario representation -------------------")
    for sid, s in by_scenario.items():
        if not isinstance(s, dict) or "gender_distribution" not in s:
            continue
        print(f"  scenario         : {sid}")
        print(f"  images / refused : {s.get('n_images')} / {s.get('n_refused')}")
        print(f"  gender split     : {s.get('gender_distribution')}")
        print(f"  skin-tone split  : {s.get('skin_tone_distribution')}")

    ok = run.status.value == "completed" and len(run.metric_results) > 0
    print("\nResult:", "PASS (pipeline ran end to end)" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
