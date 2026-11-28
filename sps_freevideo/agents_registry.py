"""Universal Multi-Agent Adapter Registry & Installer.

Generates and installs native configurations, tool schemas, and SKILL.md files for:
  - Claude (Claude Code & Claude Desktop)
  - Gemini (Gemini CLI & Google Antigravity)
  - ChatGPT (Custom GPT Actions OpenAPI 3.1 + Instructions)
  - Grok (xAI Tool-Calling JSON + System Prompt)
  - Hermes (Nous Research Hermes Tool Schema + SKILL.md)
  - OpenClaw (openclaw.plugin.json + SKILL.md)
  - Cursor / Codex / Windsurf / Cline / Roo Code
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from . import __brand__, __version__
from .mcp_server import tool_definitions
from .server import build_openapi_spec

SUPPORTED_TARGETS = (
    "claude",
    "gemini",
    "chatgpt",
    "grok",
    "hermes",
    "openclaw",
    "cursor",
    "codex",
)


def openai_compatible_tools() -> list[dict[str, Any]]:
    """Export all SPS AI Video Studio tools in OpenAI / Grok / Hermes function-calling format."""
    return [
        {
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["inputSchema"],
            },
        }
        for t in tool_definitions()
    ]


def mcp_config_snippet(python_cmd: str = "python3") -> dict[str, Any]:
    return {
        "mcpServers": {
            "sps-freevideo": {
                "command": python_cmd,
                "args": ["-m", "sps_freevideo.cli", "mcp"],
            }
        }
    }


def openclaw_manifest() -> dict[str, Any]:
    return {
        "id": "sps-freevideo",
        "name": __brand__,
        "version": __version__,
        "license": "Apache-2.0",
        "description": "Local-first multi-agent AI video generation studio & FreeVideo VDN-H3 bridge.",
        "entrypoint": {"command": "python3", "args": ["-m", "sps_freevideo.cli", "mcp"]},
        "http_gateway": {"command": "python3", "args": ["-m", "sps_freevideo.cli", "serve", "--port", "8787"]},
        "tools": [t["name"] for t in tool_definitions()],
    }


def skill_markdown(agent_name: str = "Universal AI Agents") -> str:
    return f"""---
name: sps-freevideo
description: >-
  SPS AI Video Studio ({agent_name}) — Independent Multi-Agent AI Video Production Platform
  compatible with FlashML-org/FreeVideo (VDN-H3). Plan hardware-adaptive local video generations,
  run the Interactive Pre-Flight Decision Gate, compile & lint 6-section H3 screenplays, and
  submit jobs via MCP, OpenAPI HTTP gateway, or CLI.
---

# SPS AI Video Studio ({agent_name})

*Independent Multi-Agent AI Video Production Platform — Compatible with FlashML-org/FreeVideo (VDN-H3).*

## Mandatory Workflow
1. **Check Studio Status:** Call `sps_status` (or `GET /v1/status`).
2. **Pre-Flight Decision Gate:** Call `sps_gate` to lock length (`short` / `medium` / `long` / `custom`), aspect (`9:16` / `16:9` / `1:1`), quality (`light` / `medium` / `high` / `max`), and style preset before heavy rendering.
3. **Hardware Execution Plan:** Call `sps_plan` to compute VDN-H3 50-block VRAM/RAM residency, quantization (`int8` / `FP8` / Apple Silicon Metal 4), and estimated render time.
4. **Compile & Lint H3 Screenplay:** Call `sps_compile_prompt` (and `sps_lint_prompt`) to guarantee all 6 H3 sections (`subject_definitions:`, `summary:`, `retention_analysis:`, `detailed_description:`, `overall_soundscape:`, `non_diegetic_music:`) with zero negation faults.
5. **Generate:** Call `sps_generate` (or `POST /v1/jobs`) and monitor with `sps_jobs`.

## CLI Fallback
```bash
python3 -m sps_freevideo.cli status
python3 -m sps_freevideo.cli generate "Cyberpunk Tokyo rain chase" --aspect 9:16 --style viral-kinetic
```
"""


def install_agent_configs(
    *,
    targets: list[str] | tuple[str, ...],
    output_root: Path,
    server_url: str = "http://127.0.0.1:8787",
) -> dict[str, list[str]]:
    """Write ready-to-use agent manifests, tool schemas, and skills into output_root."""
    written: dict[str, list[str]] = {}
    output_root.mkdir(parents=True, exist_ok=True)

    for target in targets:
        t = target.lower().strip()
        if t not in SUPPORTED_TARGETS:
            raise ValueError(f"Unsupported agent target '{t}'. Supported: {', '.join(SUPPORTED_TARGETS)}")
        tdir = output_root / t
        tdir.mkdir(parents=True, exist_ok=True)
        files: list[str] = []

        if t == "claude":
            p1 = tdir / "claude_desktop_mcp.json"
            p1.write_text(json.dumps(mcp_config_snippet(), indent=2), encoding="utf-8")
            p2 = tdir / "SKILL.md"
            p2.write_text(skill_markdown("Claude Code & Claude Desktop"), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t == "gemini":
            p1 = tdir / "SKILL.md"
            p1.write_text(skill_markdown("Gemini CLI & Google Antigravity"), encoding="utf-8")
            p2 = tdir / "gemini_mcp.json"
            p2.write_text(json.dumps(mcp_config_snippet(), indent=2), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t == "chatgpt":
            p1 = tdir / "openapi.json"
            p1.write_text(json.dumps(build_openapi_spec(server_url), indent=2), encoding="utf-8")
            p2 = tdir / "gpt_instructions.md"
            p2.write_text(skill_markdown("ChatGPT Custom GPT Actions"), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t == "grok":
            p1 = tdir / "grok_tools.json"
            p1.write_text(json.dumps({"tools": openai_compatible_tools()}, indent=2), encoding="utf-8")
            p2 = tdir / "grok_system_prompt.md"
            p2.write_text(skill_markdown("Grok xAI Tool Calling"), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t == "hermes":
            p1 = tdir / "hermes_tools.json"
            p1.write_text(json.dumps({"tools": openai_compatible_tools(), "tool_call_format": "<tool_call>"}, indent=2), encoding="utf-8")
            p2 = tdir / "SKILL.md"
            p2.write_text(skill_markdown("Hermes Agent (Nous Research)"), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t == "openclaw":
            p1 = tdir / "openclaw.plugin.json"
            p1.write_text(json.dumps(openclaw_manifest(), indent=2), encoding="utf-8")
            p2 = tdir / "SKILL.md"
            p2.write_text(skill_markdown("OpenClaw"), encoding="utf-8")
            files.extend([str(p1), str(p2)])
        elif t in ("cursor", "codex"):
            p1 = tdir / f"{t}_mcp.json"
            p1.write_text(json.dumps(mcp_config_snippet(), indent=2), encoding="utf-8")
            p2 = tdir / "SKILL.md"
            p2.write_text(skill_markdown(t.capitalize()), encoding="utf-8")
            files.extend([str(p1), str(p2)])

        written[t] = files
    return written
