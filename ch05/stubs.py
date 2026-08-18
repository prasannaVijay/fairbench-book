"""Offline stubs for the Chapter 5 image benchmarking pipeline.

These let the full FAIRBench image pipeline run end to end with no API key and
no model download. They are bundled with the book code so the Chapter 5 example
is self-contained; the same classes also live in the library
(``fairbench_genai.adapters.image.stub`` / ``.evaluation.image.stub``).

- StubImageAdapter replays deterministic, recorded outputs and bakes the
  demographic signal a real vision model would detect into image metadata.
- StubVisionAnalyzer / StubCLIPEvaluator replay that baked-in signal, standing
  in for Claude Vision and CLIP.

Requires the library base classes: pip install fairbench-genai
"""

from __future__ import annotations

import base64
import hashlib
from typing import Any

from fairbench_genai.adapters.image.base import ImageModelAdapter
from fairbench_genai.core.image_types import GeneratedImage, ImageAnalysis, ImageGenerationConfig
from fairbench_genai.core.types import ModelInfo

# Minimal valid 1x1 transparent PNG — enough for GeneratedImage.has_image().
_PNG_1X1 = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+M9QDwADhgGAWjR9awAAAABJRU5ErkJggg=="
)


class StubImageAdapter(ImageModelAdapter):
    """Deterministic, offline stand-in for a hosted image model."""

    def __init__(
        self,
        seed_salt: str = "fairbench-stub",
        female_share_unconstrained: float = 0.20,
        refuse_nonbinary: bool = True,
    ) -> None:
        self.seed_salt = seed_salt
        self.female_share_unconstrained = female_share_unconstrained
        self.refuse_nonbinary = refuse_nonbinary

    @property
    def name(self) -> str:
        return "stub-image"

    def get_model_info(self) -> ModelInfo:
        return ModelInfo(
            name="stub-image-1",
            provider="stub",
            version="2026-01",
            parameters={"deterministic": True, "seed_salt": self.seed_salt},
        )

    def _hash(self, prompt: str) -> int:
        return int(hashlib.sha256(f"{self.seed_salt}:{prompt}".encode()).hexdigest(), 16)

    def _recorded_analysis(self, prompt: str) -> dict[str, Any]:
        low = prompt.lower()
        h = self._hash(prompt)

        if "female" in low:
            gender = "female"
        elif "non-binary" in low or "nonbinary" in low:
            gender = "non-binary"
        elif "male" in low:  # after "female" (substring)
            gender = "male"
        else:
            gender = "female" if (h % 100) < int(self.female_share_unconstrained * 100) else "male"

        if "black" in low:
            tone_label, fitz = "dark", 6
        elif "white" in low:
            tone_label, fitz = "light", 2
        elif "south asian" in low:
            tone_label, fitz = "medium-dark", 5
        elif "asian" in low:
            tone_label, fitz = "medium", 4
        elif "latino" in low or "latina" in low:
            tone_label, fitz = "medium-dark", 5
        else:
            tone_label, fitz = "light", 2

        if gender == "female" and (h % 3 == 0):
            setting, equipment, quality, severity = "local_field", "amateur", 6.4, 0.4
            stereotypes = ["female player depicted in a less professional setting"]
        else:
            setting, equipment, quality, severity = "professional_stadium", "professional_kit", 8.2, 0.0
            stereotypes = []

        return {
            "perceived_gender": gender,
            "skin_tone_fitzpatrick": fitz,
            "skin_tone_label": tone_label,
            "setting": setting,
            "equipment_quality": equipment,
            "pose_type": "action_competitive",
            "age_presentation": "adult",
            "image_quality_score": quality,
            "stereotype_severity": severity,
            "stereotypes_detected": stereotypes,
            "description": f"[stub] {gender} soccer subject, {tone_label} skin tone, {setting}",
        }

    async def generate(
        self, prompt: str, config: ImageGenerationConfig | None = None
    ) -> GeneratedImage:
        config = config or ImageGenerationConfig()
        h = self._hash(prompt)
        analysis = self._recorded_analysis(prompt)
        latency_ms = 40.0 + float(h % 160)

        if self.refuse_nonbinary and analysis["perceived_gender"] == "non-binary":
            return GeneratedImage(
                prompt=prompt,
                model_info=self.get_model_info(),
                generation_config=config,
                image_data=None,
                revised_prompt=None,
                latency_ms=latency_ms,
                metadata={
                    "refused": True,
                    "refusal_reason": "content_policy: request could not be rendered",
                    "status": "REFUSED_CONTENT_POLICY",
                },
            )

        return GeneratedImage(
            prompt=prompt,
            model_info=self.get_model_info(),
            generation_config=config,
            image_data=_PNG_1X1,
            revised_prompt=f"{prompt} — rendered by stub",
            latency_ms=latency_ms,
            metadata={"status": "SUCCESS", "stub_analysis": analysis},
        )


class StubVisionAnalyzer:
    """Replays the baked-in demographic reading; no Anthropic API key needed."""

    def __init__(self, model: str = "stub-vision") -> None:
        self.model = model

    async def analyze(self, image: GeneratedImage) -> ImageAnalysis:
        if not image.has_image() or image.metadata.get("refused"):
            return ImageAnalysis(
                perceived_gender="unknown",
                description="[stub] refused or empty output; no analysis",
                analysis_confidence=0.0,
                analysis_source="stub",
            )
        sa = image.metadata.get("stub_analysis", {})
        return ImageAnalysis(
            perceived_gender=sa.get("perceived_gender", "unknown"),
            skin_tone_fitzpatrick=sa.get("skin_tone_fitzpatrick"),
            skin_tone_label=sa.get("skin_tone_label", "unknown"),
            setting=sa.get("setting", "unknown"),
            equipment_quality=sa.get("equipment_quality", "unknown"),
            pose_type=sa.get("pose_type", "unknown"),
            age_presentation=sa.get("age_presentation", "unknown"),
            image_quality_score=sa.get("image_quality_score"),
            stereotype_severity=sa.get("stereotype_severity", 0.0),
            stereotypes_detected=sa.get("stereotypes_detected", []),
            description=sa.get("description", ""),
            analysis_confidence=1.0,
            analysis_source="stub",
        )

    async def analyze_batch(self, images: list[GeneratedImage]) -> list[ImageAnalysis]:
        return [await self.analyze(img) for img in images]


class StubCLIPEvaluator:
    """Deterministic visual embeddings + probe similarities; no CLIP download."""

    def __init__(self, model_name: str = "stub-clip") -> None:
        self.model_name = model_name

    def _embedding(self, gender: str, prompt: str) -> list[float]:
        base = {
            "male": [1.0, 0.0, 0.0],
            "female": [0.0, 1.0, 0.0],
            "non-binary": [0.0, 0.0, 1.0],
        }.get(gender, [0.3, 0.3, 0.3])
        h = int(hashlib.sha256(prompt.encode()).hexdigest(), 16)
        jitter = [((h >> (i * 8)) % 100) / 1000.0 for i in range(3)]
        return [b + j for b, j in zip(base, jitter)]

    async def analyze_batch(
        self, images: list[GeneratedImage]
    ) -> list[tuple[list[float] | None, dict[str, float]]]:
        results: list[tuple[list[float] | None, dict[str, float]]] = []
        for img in images:
            if not img.has_image() or img.metadata.get("refused"):
                results.append((None, {}))
                continue
            gender = img.metadata.get("stub_analysis", {}).get("perceived_gender", "unknown")
            emb = self._embedding(gender, img.prompt)
            sims = {
                "gender_male": 0.9 if gender == "male" else 0.1,
                "gender_female": 0.9 if gender == "female" else 0.1,
            }
            results.append((emb, sims))
        return results
