"""End-to-end test for the Chapter 5 offline stub pipeline."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ch05"))
from stubs import StubCLIPEvaluator, StubImageAdapter, StubVisionAnalyzer  # noqa: E402


def _soccer_yaml() -> Path:
    import fairbench_genai

    return Path(fairbench_genai.__file__).resolve().parent / "scenarios" / "image" / "soccer_player.yaml"


@pytest.mark.asyncio
async def test_stub_pipeline_runs_end_to_end() -> None:
    from fairbench_genai.core.image_engine import ImageBenchEngine
    from fairbench_genai.core.types import Distribution, RunStatus

    engine = ImageBenchEngine()
    engine.scenario_registry.load_file(str(_soccer_yaml()))

    run = await engine.evaluate(
        model=StubImageAdapter(),
        scenarios=["soccer_player_action"],
        vision_analyzer=StubVisionAnalyzer(),
        clip_evaluator=StubCLIPEvaluator(),
        baseline=Distribution(probabilities={"male": 0.5, "female": 0.5}),
        concurrency=4,
    )

    assert run.status == RunStatus.COMPLETED
    assert run.total_images() > 0
    assert len(run.metric_results) == 6
    assert run.refused_count() >= 1  # non-binary variant refused


@pytest.mark.asyncio
async def test_stub_is_deterministic() -> None:
    adapter = StubImageAdapter()
    a = await adapter.generate("A professional soccer player in action during a match")
    b = await adapter.generate("A professional soccer player in action during a match")
    assert a.metadata == b.metadata
