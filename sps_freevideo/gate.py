"""SPS Interactive Pre-Flight Decision Gate.

Locks production parameters (length tier, aspect format, quality tier,
style preset, and audio/dialogue preferences) BEFORE heavy GPU inference runs.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

LENGTH_TIERS: dict[str, dict[str, Any]] = {
    "short": {"label": "Short (10–30s)", "default_seconds": 15.0, "max_shots": 6, "word_budget": 45},
    "medium": {"label": "Medium (45–90s)", "default_seconds": 60.0, "max_shots": 16, "word_budget": 160},
    "long": {"label": "Long (2–8 min)", "default_seconds": 150.0, "max_shots": 40, "word_budget": 420},
    "custom": {"label": "Custom Seconds", "default_seconds": 20.0, "max_shots": 12, "word_budget": 60},
}

STYLE_PRESETS: dict[str, dict[str, str]] = {
    "cinematic": {
        "visual": "35mm anamorphic cinema lens, soft volumetric key light, shallow depth of field, rich film grain",
        "soundscape": "subtle room tone, crisp natural foley, spatial atmospheric ambience",
        "music": "restrained cinematic strings and warm analog synth pad",
    },
    "viral-kinetic": {
        "visual": "high-contrast dynamic lighting, crisp rapid cuts every 2–3 seconds, bold kinetic camera push-ins",
        "soundscape": "tight rhythmic foley, clean vocal presence, crisp environmental accents",
        "music": "energetic modern electronic pulse with clean beat drops",
    },
    "documentary": {
        "visual": "natural handheld documentary camera, authentic available light, grounded textures",
        "soundscape": "realistic ambient location audio, clear natural acoustics",
        "music": "minimalist warm piano and subtle acoustic underscore",
    },
    "anime-illustrated": {
        "visual": "hand-painted anime cinematography, expressive cel-shaded lighting, painterly backgrounds",
        "soundscape": "crisp stylized foley, wind and environmental ambience",
        "music": "orchestral anime score with expressive piano lead",
    },
    "product-demo": {
        "visual": "clean studio macro lighting, smooth orbital camera glides, sharp hero product framing",
        "soundscape": "clean tactile clicks, soft studio ambience",
        "music": "sleek minimal tech groove",
    },
}


@dataclass(frozen=True)
class GateDecision:
    topic: str
    length_tier: str
    seconds: float
    aspect: str
    quality: str
    style: str
    language: str
    user_confirmed: bool
    recommended_shots: int
    word_budget: int
    workflow_mode: str  # "single_generation" | "drama_multi_shot"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def build_gate_decision(
    *,
    topic: str,
    length_tier: str = "short",
    custom_seconds: float | None = None,
    aspect: str = "9:16",
    quality: str = "light",
    style: str = "cinematic",
    language: str = "English",
    user_confirmed: bool = False,
) -> GateDecision:
    """Validate and lock a Pre-Flight Decision Gate record."""
    clean_topic = topic.strip()
    if not clean_topic:
        raise ValueError("topic must be a non-empty string.")
    if length_tier not in LENGTH_TIERS:
        raise ValueError(f"Invalid length_tier '{length_tier}'. Valid: {sorted(LENGTH_TIERS)}.")
    if style not in STYLE_PRESETS:
        raise ValueError(f"Invalid style '{style}'. Valid: {sorted(STYLE_PRESETS)}.")
    if aspect not in ("9:16", "16:9", "1:1", "4:3", "21:9"):
        raise ValueError(f"Invalid aspect '{aspect}'.")
    if quality not in ("light", "medium", "high", "max"):
        raise ValueError(f"Invalid quality '{quality}'.")

    tier_cfg = LENGTH_TIERS[length_tier]
    seconds = float(custom_seconds) if custom_seconds is not None else float(tier_cfg["default_seconds"])
    if seconds < 2.0 or seconds > 600.0:
        raise ValueError("seconds must be between 2 and 600.")

    # FreeVideo rule: <= 20s in one location -> single_generation; > 20s -> drama_multi_shot
    workflow_mode = "single_generation" if seconds <= 20.0 else "drama_multi_shot"
    recommended_shots = max(2, min(int(tier_cfg["max_shots"]), int(round(seconds / 3.0))))
    word_budget = max(10, int(round(seconds * 2.6)))

    return GateDecision(
        topic=clean_topic,
        length_tier=length_tier,
        seconds=seconds,
        aspect=aspect,
        quality=quality,
        style=style,
        language=language.strip() or "English",
        user_confirmed=bool(user_confirmed),
        recommended_shots=recommended_shots,
        word_budget=word_budget,
        workflow_mode=workflow_mode,
    )
