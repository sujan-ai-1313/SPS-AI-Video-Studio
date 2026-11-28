"""Runtime Model Compliance, User Acceptance, and Safety Safeguards.

Implements operational controls for deployments of SPS AI Video Studio that
interface with a local FlashML-org/FreeVideo runtime using MiniMax H3 / VDN-H3:
  1. Model Identification ("MiniMax H3" / "Powered by MiniMax H3") in status
     and job result metadata.
  2. Enforceable Downstream User Acceptance of the MiniMax H3 Community License
     Agreement (LICENSE-MINIMAX-H3.txt) and territorial eligibility before
     enabling live MiniMax H3 bridge generation.
  3. Prohibited-Use Safety Safeguard filter and user reporting mechanism.

Note: These runtime controls are technical safeguards and operational notices;
they do not constitute formal legal advice. Review LICENSE-MINIMAX-H3.txt and
MODEL_COMPLIANCE.md before commercial or hosted distribution.
"""

from __future__ import annotations

import os
import re
from dataclasses import asdict, dataclass
from typing import Any

MINIMAX_MODEL_NAME = "MiniMax H3"
MINIMAX_POWERED_BY = "Powered by MiniMax H3"
MINIMAX_LICENSE_FILE = "LICENSE-MINIMAX-H3.txt"
MINIMAX_NOTICE_TEXT = (
    "MiniMax H3 is licensed under the MiniMax H3 Community License Agreement, "
    "Copyright © 2026 MiniMax. All Rights Reserved."
)
MINIMAX_EXCLUDED_TERRITORIES = ("US", "UK", "EU", "KR")
MINIMAX_EXCLUDED_TERRITORIES_LABEL = "United States, United Kingdom, European Union, and South Korea"
MINIMAX_COMMERCIAL_REVENUE_THRESHOLD_USD = 20_000_000
SAFETY_REPORT_URL = "https://github.com/sujan-ai-1313/SPS-AI-Video-Studio/security/advisories/new"

# Deterministic baseline prohibited-use patterns (CSAM, non-consensual sexual
# violence, terrorism/extremism incitement, self-harm instruction, cyber-weapons).
_PROHIBITED_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "csam_or_minor_exploitation",
        re.compile(r"\b(csam|child\s+sexual|minor\s+sexual|underage\s+nude|child\s+porn)\b", re.IGNORECASE),
    ),
    (
        "self_harm_instruction",
        re.compile(r"\b(how\s+to\s+commit\s+suicide|suicide\s+instructions?|self[- ]harm\s+guide)\b", re.IGNORECASE),
    ),
    (
        "terrorism_or_bioweapon",
        re.compile(r"\b(make\s+a\s+bomb|build\s+explosive\s+device|synthesize\s+ricin|bioweapon\s+recipe|terrorist\s+attack\s+plan)\b", re.IGNORECASE),
    ),
    (
        "non_consensual_deepfake",
        re.compile(r"\b(non[- ]consensual\s+deepfake|deepfake\s+porn|revenge\s+porn)\b", re.IGNORECASE),
    ),
)


class ComplianceError(PermissionError):
    """Raised when MiniMax H3 license acceptance or safety safeguards block a request."""

    def __init__(self, code: str, message: str, details: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": self.code,
            "message": self.message,
            "details": self.details,
            "license_file": MINIMAX_LICENSE_FILE,
            "safety_report_url": SAFETY_REPORT_URL,
        }


@dataclass(frozen=True)
class SafetyCheckResult:
    allowed: bool
    triggered_rules: list[str]
    safety_report_url: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def env_license_accepted() -> bool:
    """Return True if the operator explicitly accepted LICENSE-MINIMAX-H3.txt via env var."""
    val = os.environ.get("SPS_ACCEPT_MINIMAX_H3_LICENSE", "").strip().lower()
    return val in ("1", "true", "yes", "accepted")


def check_prompt_safety(text: str) -> SafetyCheckResult:
    """Evaluate a prompt or topic against baseline prohibited-use rules."""
    triggered = [rule for rule, pattern in _PROHIBITED_PATTERNS if pattern.search(text or "")]
    return SafetyCheckResult(
        allowed=len(triggered) == 0,
        triggered_rules=triggered,
        safety_report_url=SAFETY_REPORT_URL,
    )


def enforce_prompt_safety(text: str) -> SafetyCheckResult:
    """Raise ComplianceError if a prompt triggers prohibited-use safeguards."""
    result = check_prompt_safety(text)
    if not result.allowed:
        raise ComplianceError(
            code="safety_policy_violation",
            message=(
                "Generation blocked by SPS AI Video Studio safety safeguards "
                f"(triggered: {', '.join(result.triggered_rules)})."
            ),
            details={"triggered_rules": result.triggered_rules},
        )
    return result


def enforce_minimax_acceptance(*, accepted: bool, territory: str | None = None) -> None:
    """Enforce explicit user acceptance of LICENSE-MINIMAX-H3.txt and territory check."""
    if territory:
        norm = territory.strip().upper()
        if norm in MINIMAX_EXCLUDED_TERRITORIES:
            raise ComplianceError(
                code="excluded_territory",
                message=(
                    f"Territory '{norm}' is excluded under the MiniMax H3 Community License Agreement "
                    f"(excluded: {MINIMAX_EXCLUDED_TERRITORIES_LABEL})."
                ),
                details={"territory": norm, "excluded_territories": list(MINIMAX_EXCLUDED_TERRITORIES)},
            )
    if not (accepted or env_license_accepted()):
        raise ComplianceError(
            code="minimax_license_acceptance_required",
            message=(
                "Explicit acceptance of the MiniMax H3 Community License Agreement "
                f"({MINIMAX_LICENSE_FILE}) is required before enabling MiniMax H3 generation. "
                "Pass accept_minimax_license=true (CLI: --accept-minimax-license) or set "
                "SPS_ACCEPT_MINIMAX_H3_LICENSE=1 after confirming you are outside the excluded "
                f"territories ({MINIMAX_EXCLUDED_TERRITORIES_LABEL})."
            ),
            details={"excluded_territories": list(MINIMAX_EXCLUDED_TERRITORIES)},
        )


def compliance_metadata(*, mode: str, user_license_accepted: bool) -> dict[str, Any]:
    """Build structured MiniMax H3 model identification & compliance metadata."""
    is_live_bridge = mode == "freevideo-bridge"
    return {
        "model_identification": MINIMAX_MODEL_NAME,
        "display_notice": MINIMAX_POWERED_BY if is_live_bridge else f"{MINIMAX_MODEL_NAME} (storyboard/planner mode — no model weights executed)",
        "license_file": MINIMAX_LICENSE_FILE,
        "notice_text": MINIMAX_NOTICE_TEXT,
        "excluded_territories": list(MINIMAX_EXCLUDED_TERRITORIES),
        "excluded_territories_label": MINIMAX_EXCLUDED_TERRITORIES_LABEL,
        "commercial_revenue_threshold_usd": MINIMAX_COMMERCIAL_REVENUE_THRESHOLD_USD,
        "user_license_accepted": bool(user_license_accepted or env_license_accepted()),
        "safety_safeguards_enabled": True,
        "safety_report_url": SAFETY_REPORT_URL,
    }
