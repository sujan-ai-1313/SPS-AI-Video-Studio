"""6-Section H3 Prompt Compiler & 5-Fault Quality Linter.

Compiles structured story ideas into FreeVideo's exact MiniMax H3 prompt grammar:
  1. subject_definitions:
  2. summary:
  3. retention_analysis:
  4. detailed_description: (with [Shot N] 2–4s cuts & (S#) <d>[Lang] ...</d>)
  5. overall_soundscape:
  6. non_diegetic_music:

Lints prompts against the 5 known H3 generation faults:
  - Negation words ("no ", "without ", "don't", "never", "avoid")
  - Stray lettering / small unreadable text
  - Tiny faces in ultra-wide shots
  - Third-party brand/watermark marks
  - Missing required H3 sections or malformed dialogue tags
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Any

from .gate import STYLE_PRESETS

REQUIRED_SECTIONS = (
    "subject_definitions:",
    "summary:",
    "retention_analysis:",
    "detailed_description:",
    "overall_soundscape:",
    "non_diegetic_music:",
)

NEGATION_PATTERN = re.compile(
    r"\b(no|not|never|without|don't|do not|cannot|can't|avoid|none|nothing|neither)\b",
    re.IGNORECASE,
)

BRAND_PATTERN = re.compile(
    r"\b(tiktok|youtube|netflix|disney|marvel|coca-cola|nike|apple logo|watermark|shutterstock|getty)\b",
    re.IGNORECASE,
)

SMALL_TEXT_PATTERN = re.compile(
    r"\b(tiny text|small text|fine print|paragraphs? of text|subtitles? burned|credits roll)\b",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class LintReport:
    passed: bool
    score: int  # 0-100
    faults: list[str]
    warnings: list[str]
    shot_count: int
    has_dialogue: bool

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class CompiledPrompt:
    prompt: str
    shots: list[dict[str, Any]]
    lint: LintReport

    def to_dict(self) -> dict[str, Any]:
        return {
            "prompt": self.prompt,
            "shots": self.shots,
            "lint": self.lint.to_dict(),
        }


def sanitize_positive_phrasing(text: str) -> str:
    """Strip common negation phrasing so H3 renders only what IS present."""
    cleaned = re.sub(r"\bno\s+watermarks?\b", "clean unobstructed frame", text, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bno\s+text\b", "pure visual frame", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\bwithout\s+blur\b", "crisp sharp focus", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def compile_h3_prompt(
    *,
    topic: str,
    style: str = "cinematic",
    seconds: float = 15.0,
    language: str = "English",
    subjects: list[str] | None = None,
    dialogue_lines: list[str] | None = None,
    shot_count: int | None = None,
) -> CompiledPrompt:
    """Compile a plain-English concept into a compliant 6-section H3 prompt."""
    clean_topic = sanitize_positive_phrasing(topic)
    if not clean_topic:
        raise ValueError("topic must not be empty.")
    preset = STYLE_PRESETS.get(style, STYLE_PRESETS["cinematic"])

    num_shots = shot_count if shot_count is not None else max(3, min(8, int(round(seconds / 3.0))))
    per_shot = round(seconds / num_shots, 2)

    subj_list = subjects if subjects else [
        f"Lead presenter focused on {clean_topic}, wearing clean modern dark-slate jacket, warm confident expression"
    ]
    subj_lines = [f"<Subject {idx}>: {sanitize_positive_phrasing(s)}." for idx, s in enumerate(subj_list, start=1)]

    shots: list[dict[str, Any]] = []
    shot_blocks: list[str] = []
    framings = [
        "Medium close-up establishing hook",
        "Dynamic tracking medium shot",
        "Over-the-shoulder detail close-up",
        "Low-angle hero reveal",
        "Crisp close-up reaction and payoff",
    ]
    cameras = [
        "smooth slow dolly-in",
        "steady lateral gimbal glide",
        "gentle handheld push-in",
        "controlled orbital arc",
        "locked cinematic composition with subtle breathing motion",
    ]

    lines_pool = dialogue_lines or []
    for idx in range(num_shots):
        t0 = round(idx * per_shot, 2)
        t1 = round(min(seconds, (idx + 1) * per_shot), 2)
        framing = framings[idx % len(framings)]
        camera = cameras[idx % len(cameras)]
        action = f"<Subject 1> demonstrates beat {idx + 1} of {clean_topic} with clear physical motion and visual clarity."
        dialogue_part = ""
        if idx < len(lines_pool) and lines_pool[idx].strip():
            speaker_num = (idx % max(1, len(subj_list))) + 1
            dialogue_part = f' (S{speaker_num}) <d>[{language}] {lines_pool[idx].strip()}</d>'
        shot_text = (
            f"[Shot {idx + 1}] ({t0:.1f}s–{t1:.1f}s) {framing}. "
            f"Camera: {camera}. Visuals: {preset['visual']}. {action}{dialogue_part}"
        )
        shot_blocks.append(shot_text)
        shots.append({
            "shot": idx + 1,
            "start_s": t0,
            "end_s": t1,
            "framing": framing,
            "camera": camera,
            "description": shot_text,
        })

    prompt = "\n".join([
        "subject_definitions:",
        *subj_lines,
        "",
        "summary:",
        f"A {seconds:.1f}-second {style} visual story about {clean_topic}, structured in {num_shots} tight cuts for immediate viewer retention.",
        "",
        "retention_analysis:",
        f"Opens with an immediate visual hook in the first 2.5 seconds, shifts framing every {per_shot:.1f}s, and resolves with a clear payoff beat.",
        "",
        "detailed_description:",
        *shot_blocks,
        "",
        "overall_soundscape:",
        f"{preset['soundscape']}.",
        "",
        "non_diegetic_music:",
        f"{preset['music']}.",
    ])

    lint = lint_h3_prompt(prompt)
    return CompiledPrompt(prompt=prompt, shots=shots, lint=lint)


def lint_h3_prompt(prompt: str) -> LintReport:
    """Validate an H3 prompt against structure and the 5 H3 generation faults."""
    faults: list[str] = []
    warnings: list[str] = []

    if not prompt or not prompt.strip():
        return LintReport(passed=False, score=0, faults=["Prompt is empty."], warnings=[], shot_count=0, has_dialogue=False)

    for section in REQUIRED_SECTIONS:
        if section not in prompt:
            faults.append(f"Missing required H3 section: '{section}'")

    shot_matches = re.findall(r"\[Shot\s+\d+\]", prompt)
    shot_count = len(shot_matches)
    if shot_count == 0:
        faults.append("Missing [Shot N] cut markers inside detailed_description.")

    negations = NEGATION_PATTERN.findall(prompt)
    if negations:
        unique_negs = sorted({n.lower() for n in negations})
        faults.append(f"Negation words detected ({', '.join(unique_negs[:5])}); H3 requires describing only what IS present.")

    brands = BRAND_PATTERN.findall(prompt)
    if brands:
        faults.append(f"Third-party brand or watermark reference detected ({', '.join(sorted({b.lower() for b in brands}))}).")

    if SMALL_TEXT_PATTERN.search(prompt):
        warnings.append("Potential small/unreadable on-screen text detected; avoid text under 14px.")

    if "wide shot" in prompt.lower() and "face" in prompt.lower():
        warnings.append("Faces in wide shots may lose detail; prefer medium or close-up framing for faces.")

    has_dialogue = "<d>" in prompt and "</d>" in prompt
    if ("<d>" in prompt) != ("</d>" in prompt):
        faults.append("Unclosed <d>...</d> dialogue tag detected.")

    score = max(0, 100 - (len(faults) * 20) - (len(warnings) * 5))
    return LintReport(
        passed=len(faults) == 0,
        score=score,
        faults=faults,
        warnings=warnings,
        shot_count=shot_count,
        has_dialogue=has_dialogue,
    )
