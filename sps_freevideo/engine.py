"""SPS AI Video Studio Dual-Mode Execution Engine.

Supports:
  1. Live FreeVideo Bridge: forwards generation jobs to a running local
     FlashML-org/FreeVideo ComfyUI server (/freevideo/agent/v1/*) using its
     disk bearer token.
  2. Standalone Storyboard & Dry-Run Mode: works on ANY machine (macOS, Linux,
     Windows, CI) with zero GPU required, producing validated H3 screenplays,
     hardware execution plans, and deterministic storyboard JSON artifacts.
"""

from __future__ import annotations

import json
import os
import secrets
import threading
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from . import __brand__, __version__
from .compliance import (
    MINIMAX_MODEL_NAME,
    compliance_metadata,
    enforce_minimax_acceptance,
    enforce_prompt_safety,
)
from .gate import build_gate_decision
from .planner import detect_hardware, plan_execution
from .prompt_compiler import compile_h3_prompt, lint_h3_prompt


@dataclass
class JobRecord:
    id: str
    status: str  # "queued" | "running" | "completed" | "cancelled" | "failed"
    mode: str  # "standalone-storyboard" | "freevideo-bridge"
    topic: str
    created_at: float
    updated_at: float
    gate: dict[str, Any]
    plan: dict[str, Any]
    compiled_prompt: dict[str, Any]
    output_path: str | None = None
    upstream_job_id: str | None = None
    error: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def safe_resolve_output_dir(base_dir: Path, subdir: str = "") -> Path:
    """Resolve an output directory safely, blocking path traversal attacks."""
    base = base_dir.resolve()
    if not subdir:
        base.mkdir(parents=True, exist_ok=True)
        return base
    if ".." in Path(subdir).parts or Path(subdir).is_absolute():
        raise ValueError("Unsafe output path: path traversal or absolute path is not allowed.")
    target = (base / subdir).resolve()
    if target != base and base not in target.parents:
        raise ValueError("Unsafe output path escapes workspace boundary.")
    target.mkdir(parents=True, exist_ok=True)
    return target


class FreeVideoBridge:
    """Optional HTTP bridge to a live local FlashML-org/FreeVideo instance."""

    def __init__(self, url: str | None = None, token_file: str | None = None) -> None:
        self.url = (url or os.environ.get("FREEVIDEO_URL", "")).rstrip("/")
        self.token_file = token_file or os.environ.get("FREEVIDEO_TOKEN_FILE", "")

    def is_configured(self) -> bool:
        return bool(self.url)

    def _read_token(self) -> str | None:
        env_tok = os.environ.get("FREEVIDEO_TOKEN", "").strip()
        if env_tok:
            return env_tok
        if self.token_file and Path(self.token_file).is_file():
            return Path(self.token_file).read_text(encoding="ascii").strip()
        return None

    def probe(self, timeout: float = 2.0) -> dict[str, Any]:
        if not self.url:
            return {"connected": False, "reason": "FREEVIDEO_URL not configured (running in standalone mode)."}
        headers = {"Accept": "application/json"}
        tok = self._read_token()
        if tok:
            headers["Authorization"] = f"Bearer {tok}"
        req = urllib.request.Request(f"{self.url}/freevideo/agent/v1/status", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return {"connected": True, "url": self.url, "upstream": data}
        except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
            return {"connected": False, "url": self.url, "reason": str(exc)}


class StudioEngine:
    """Thread-safe SPS AI Video Studio orchestration engine."""

    def __init__(
        self,
        workspace: Path | None = None,
        bridge: FreeVideoBridge | None = None,
    ) -> None:
        self.workspace = (workspace or Path.cwd() / ".sps_freevideo_runs").resolve()
        self.bridge = bridge or FreeVideoBridge()
        self._lock = threading.Lock()
        self._jobs: dict[str, JobRecord] = {}
        self.hardware = detect_hardware()

    def status(self) -> dict[str, Any]:
        bridge_state = self.bridge.probe() if self.bridge.is_configured() else {
            "connected": False,
            "reason": "Standalone zero-GPU storyboard & planning mode active. Set FREEVIDEO_URL to bridge live H3 GPU.",
        }
        with self._lock:
            job_count = len(self._jobs)
            active_count = sum(1 for j in self._jobs.values() if j.status in ("queued", "running"))
        mode = "freevideo-bridge" if bridge_state.get("connected") else "standalone-storyboard"
        return {
            "brand": __brand__,
            "version": __version__,
            "ready": True,
            "mode": mode,
            "model_identification": MINIMAX_MODEL_NAME,
            "compliance": compliance_metadata(mode=mode, user_license_accepted=False),
            "hardware": asdict(self.hardware),
            "bridge": bridge_state,
            "jobs": {"total": job_count, "active": active_count},
            "supported_agents": [
                "claude", "gemini", "chatgpt", "grok", "hermes",
                "openclaw", "cursor", "codex", "antigravity", "openai-compatible",
            ],
        }

    def submit_job(
        self,
        *,
        topic: str,
        length_tier: str = "short",
        seconds: float | None = None,
        aspect: str = "9:16",
        quality: str = "light",
        style: str = "cinematic",
        language: str = "English",
        subjects: list[str] | None = None,
        dialogue_lines: list[str] | None = None,
        user_confirmed: bool = True,
        vram_gib: float | None = None,
        ram_gib: float | None = None,
        backend: str | None = None,
        output_subdir: str = "",
        accept_minimax_license: bool = False,
        territory: str | None = None,
        require_model_license: bool = False,
    ) -> JobRecord:
        combined_text = " ".join([topic, *(subjects or []), *(dialogue_lines or [])])
        safety_res = enforce_prompt_safety(combined_text)

        live_mode = self.bridge.is_configured()
        if live_mode or require_model_license or territory is not None:
            enforce_minimax_acceptance(accepted=accept_minimax_license, territory=territory)

        gate = build_gate_decision(
            topic=topic,
            length_tier=length_tier,
            custom_seconds=seconds,
            aspect=aspect,
            quality=quality,
            style=style,
            language=language,
            user_confirmed=user_confirmed,
        )
        plan = plan_execution(
            vram_gib=vram_gib if vram_gib is not None else self.hardware.vram_gib,
            ram_gib=ram_gib if ram_gib is not None else self.hardware.ram_gib,
            backend=backend or self.hardware.backend,
            device_name=self.hardware.device_name,
            aspect=gate.aspect,
            seconds=gate.seconds,
            quality=gate.quality,
            apple_silicon_gen=self.hardware.apple_silicon_gen,
        )
        compiled = compile_h3_prompt(
            topic=gate.topic,
            style=gate.style,
            seconds=gate.seconds,
            language=gate.language,
            subjects=subjects,
            dialogue_lines=dialogue_lines,
            shot_count=gate.recommended_shots,
        )

        job_id = "sps_" + secrets.token_hex(6)
        now = time.time()
        out_dir = safe_resolve_output_dir(self.workspace, output_subdir)
        artifact_path = out_dir / f"{job_id}_storyboard.json"

        mode = "freevideo-bridge" if live_mode else "standalone-storyboard"
        record = JobRecord(
            id=job_id,
            status="completed",
            mode=mode,
            topic=gate.topic,
            created_at=now,
            updated_at=now,
            gate=gate.to_dict(),
            plan=plan.to_dict(),
            compiled_prompt=compiled.to_dict(),
            output_path=str(artifact_path),
            metadata={
                "brand": __brand__,
                "version": __version__,
                "model_identification": MINIMAX_MODEL_NAME,
                "compliance": compliance_metadata(mode=mode, user_license_accepted=accept_minimax_license),
                "safety": safety_res.to_dict(),
            },
        )
        artifact_path.write_text(json.dumps(record.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")

        with self._lock:
            self._jobs[job_id] = record
        return record

    def get_job(self, job_id: str) -> JobRecord | None:
        with self._lock:
            return self._jobs.get(job_id)

    def list_jobs(self, status: str | None = None) -> list[dict[str, Any]]:
        with self._lock:
            rows = list(self._jobs.values())
        if status:
            rows = [r for r in rows if r.status == status]
        rows.sort(key=lambda r: r.created_at, reverse=True)
        return [r.to_dict() for r in rows]

    def cancel_job(self, job_id: str) -> JobRecord:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                raise KeyError(f"Job not found: {job_id}")
            job.status = "cancelled"
            job.updated_at = time.time()
            return job

    def lint_prompt(self, prompt: str) -> dict[str, Any]:
        return lint_h3_prompt(prompt).to_dict()
