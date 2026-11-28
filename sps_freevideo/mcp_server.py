"""Stdio JSON-RPC 2.0 MCP Server for SPS AI Video Studio.

Works natively with:
  - Claude Code & Claude Desktop
  - Google Gemini CLI & Antigravity
  - Cursor, Codex, Windsurf, Cline, Roo Code
  - OpenClaw & Hermes MCP clients
"""

from __future__ import annotations

import json
import sys
import threading
from typing import Any, TextIO

from . import __brand__, __version__
from .compliance import ComplianceError
from .engine import StudioEngine
from .gate import build_gate_decision
from .planner import plan_execution
from .prompt_compiler import compile_h3_prompt, lint_h3_prompt

PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

MCP_INSTRUCTIONS = (
    "SPS AI Video Studio — Independent Multi-Agent AI Video Production Platform compatible with FlashML-org/FreeVideo (VDN-H3). "
    "Call sps_status first, lock parameters with sps_gate, verify GPU/RAM residency with sps_plan, "
    "compile and lint 6-section H3 prompts with sps_compile_prompt / sps_lint_prompt, "
    "and submit jobs with sps_generate."
)


def tool_definitions() -> list[dict[str, Any]]:
    read_hint = {"readOnlyHint": True, "openWorldHint": False}
    write_hint = {"readOnlyHint": False, "destructiveHint": False, "openWorldHint": False}
    return [
        {
            "name": "sps_status",
            "title": "SPS AI Video Studio Status",
            "description": "Check hardware capabilities, bridge connectivity, supported agents, and job queue status.",
            "annotations": read_hint,
            "inputSchema": {"type": "object", "properties": {}, "additionalProperties": False},
        },
        {
            "name": "sps_gate",
            "title": "Pre-Flight Decision Gate",
            "description": "Lock video length tier, aspect ratio, quality tier, style preset, and shot/word budgets before generation.",
            "annotations": read_hint,
            "inputSchema": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string", "description": "Core video topic or story idea"},
                    "length_tier": {"type": "string", "enum": ["short", "medium", "long", "custom"], "default": "short"},
                    "custom_seconds": {"type": "number", "minimum": 2, "maximum": 600},
                    "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1", "4:3", "21:9"], "default": "9:16"},
                    "quality": {"type": "string", "enum": ["light", "medium", "high", "max"], "default": "light"},
                    "style": {"type": "string", "enum": ["cinematic", "viral-kinetic", "documentary", "anime-illustrated", "product-demo"], "default": "cinematic"},
                    "language": {"type": "string", "default": "English"},
                    "user_confirmed": {"type": "boolean", "default": True},
                },
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_plan",
            "title": "Hardware-Adaptive Execution Planner",
            "description": "Compute VDN-H3 50-block transformer residency, VAE residency, quantization (int8/FP8/Metal), disk streaming, and runtime estimate.",
            "annotations": read_hint,
            "inputSchema": {
                "type": "object",
                "properties": {
                    "vram_gib": {"type": "number", "minimum": 1, "default": 16},
                    "ram_gib": {"type": "number", "minimum": 4, "default": 24},
                    "backend": {"type": "string", "enum": ["cuda", "metal", "cpu-preview"], "default": "cuda"},
                    "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1", "4:3", "21:9"], "default": "16:9"},
                    "seconds": {"type": "number", "minimum": 1, "maximum": 600, "default": 10},
                    "quality": {"type": "string", "enum": ["light", "medium", "high", "max"], "default": "light"},
                    "apple_silicon_gen": {"type": "integer", "minimum": 0, "maximum": 10, "default": 5},
                },
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_compile_prompt",
            "title": "Compile 6-Section H3 Prompt",
            "description": "Compile a plain-English idea into FreeVideo's 6-section H3 screenplay format with [Shot N] cuts, dialogue tags, and automated 5-fault linting.",
            "annotations": read_hint,
            "inputSchema": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "style": {"type": "string", "enum": ["cinematic", "viral-kinetic", "documentary", "anime-illustrated", "product-demo"], "default": "cinematic"},
                    "seconds": {"type": "number", "default": 15},
                    "language": {"type": "string", "default": "English"},
                    "subjects": {"type": "array", "items": {"type": "string"}},
                    "dialogue_lines": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_lint_prompt",
            "title": "Lint H3 Prompt",
            "description": "Audit an H3 prompt for missing sections, negation words, third-party marks, tiny text, and dialogue syntax.",
            "annotations": read_hint,
            "inputSchema": {
                "type": "object",
                "properties": {"prompt": {"type": "string"}},
                "required": ["prompt"],
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_generate",
            "title": "Generate Video / Storyboard Job",
            "description": "Run the Pre-Flight Gate, Hardware Planner, H3 Prompt Compiler, and submit a video/storyboard job.",
            "annotations": write_hint,
            "inputSchema": {
                "type": "object",
                "properties": {
                    "topic": {"type": "string"},
                    "length_tier": {"type": "string", "enum": ["short", "medium", "long", "custom"], "default": "short"},
                    "seconds": {"type": "number", "minimum": 2, "maximum": 600},
                    "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1", "4:3", "21:9"], "default": "9:16"},
                    "quality": {"type": "string", "enum": ["light", "medium", "high", "max"], "default": "light"},
                    "style": {"type": "string", "enum": ["cinematic", "viral-kinetic", "documentary", "anime-illustrated", "product-demo"], "default": "cinematic"},
                    "language": {"type": "string", "default": "English"},
                    "subjects": {"type": "array", "items": {"type": "string"}},
                    "dialogue_lines": {"type": "array", "items": {"type": "string"}},
                    "accept_minimax_license": {"type": "boolean", "default": False},
                    "territory": {"type": "string"},
                    "require_model_license": {"type": "boolean", "default": False},
                },
                "required": ["topic"],
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_jobs",
            "title": "List Studio Jobs",
            "description": "List submitted SPS AI Video Studio jobs, optionally filtered by status.",
            "annotations": read_hint,
            "inputSchema": {
                "type": "object",
                "properties": {"status": {"type": "string"}},
                "additionalProperties": False,
            },
        },
        {
            "name": "sps_cancel",
            "title": "Cancel Studio Job",
            "description": "Cancel a job by its ID.",
            "annotations": {"readOnlyHint": False, "destructiveHint": True, "openWorldHint": False},
            "inputSchema": {
                "type": "object",
                "properties": {"id": {"type": "string"}},
                "required": ["id"],
                "additionalProperties": False,
            },
        },
    ]


PROMPTS = [
    {
        "name": "sps_viral_short",
        "title": "SPS Viral Short Director",
        "description": "End-to-end 15–30s 9:16 viral short production workflow with Pre-Flight Gate, H3 compiler, and hardware planning.",
        "arguments": [
            {"name": "topic", "description": "Video topic or hook", "required": True},
            {"name": "style", "description": "Style preset (cinematic, viral-kinetic, documentary, anime-illustrated, product-demo)", "required": False},
        ],
    }
]


class MCPServer:
    """Zero-dependency stdio JSON-RPC 2.0 MCP server."""

    def __init__(self, engine: StudioEngine | None = None, out: TextIO | None = None) -> None:
        self.engine = engine or StudioEngine()
        self.out = out or sys.stdout
        self._lock = threading.Lock()

    def _send(self, payload: dict[str, Any]) -> None:
        line = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        with self._lock:
            self.out.write(line + "\n")
            self.out.flush()

    def handle_message(self, message: dict[str, Any]) -> dict[str, Any] | None:
        method = message.get("method")
        identity = message.get("id")
        params = message.get("params") or {}
        if identity is None:
            return None  # notification
        try:
            result = self.dispatch(method, params)
            return {"jsonrpc": "2.0", "id": identity, "result": result}
        except ComplianceError as exc:
            return {"jsonrpc": "2.0", "id": identity, "error": {"code": -32045, "message": exc.message, "data": exc.to_dict()}}
        except KeyError as exc:
            return {"jsonrpc": "2.0", "id": identity, "error": {"code": -32601, "message": str(exc)}}
        except ValueError as exc:
            return {"jsonrpc": "2.0", "id": identity, "error": {"code": -32602, "message": str(exc)}}
        except Exception as exc:  # noqa: BLE001
            return {"jsonrpc": "2.0", "id": identity, "error": {"code": -32603, "message": f"Internal error: {exc}"}}

    def dispatch(self, method: str | None, params: dict[str, Any]) -> dict[str, Any]:
        if method == "initialize":
            req_ver = params.get("protocolVersion")
            return {
                "protocolVersion": req_ver if req_ver in PROTOCOLS else PROTOCOLS[0],
                "capabilities": {
                    "tools": {"listChanged": False},
                    "prompts": {"listChanged": False},
                    "resources": {"listChanged": False},
                },
                "serverInfo": {"name": "sps-freevideo", "title": __brand__, "version": __version__},
                "instructions": MCP_INSTRUCTIONS,
            }
        if method == "ping":
            return {}
        if method == "tools/list":
            return {"tools": tool_definitions()}
        if method == "prompts/list":
            return {"prompts": PROMPTS}
        if method == "prompts/get":
            name = params.get("name")
            if name != "sps_viral_short":
                raise KeyError(f"Unknown prompt: {name}")
            args = params.get("arguments") or {}
            topic = args.get("topic") or "an AI filmmaking breakthrough"
            style = args.get("style") or "viral-kinetic"
            return {
                "description": PROMPTS[0]["description"],
                "messages": [
                    {
                        "role": "user",
                        "content": {
                            "type": "text",
                            "text": (
                                f"Produce a viral 9:16 short about '{topic}' in '{style}' style using SPS AI Video Studio:\n"
                                "1. Call sps_status.\n"
                                "2. Call sps_gate to lock length, format, and style.\n"
                                "3. Call sps_plan to verify hardware residency and runtime estimate.\n"
                                "4. Call sps_generate to compile, lint, and queue the 6-section H3 storyboard."
                            ),
                        },
                    }
                ],
            }
        if method == "tools/call":
            return self._call_tool(params.get("name"), params.get("arguments") or {})
        raise KeyError(f"Method not found: {method}")

    def _call_tool(self, name: str | None, args: dict[str, Any]) -> dict[str, Any]:
        if name == "sps_status":
            data: Any = self.engine.status()
        elif name == "sps_gate":
            data = build_gate_decision(**args).to_dict()
        elif name == "sps_plan":
            data = plan_execution(
                vram_gib=float(args.get("vram_gib", 16.0)),
                ram_gib=float(args.get("ram_gib", 24.0)),
                backend=str(args.get("backend", "cuda")),
                aspect=str(args.get("aspect", "16:9")),
                seconds=float(args.get("seconds", 10.0)),
                quality=str(args.get("quality", "light")),
                apple_silicon_gen=int(args.get("apple_silicon_gen", 5)),
            ).to_dict()
        elif name == "sps_compile_prompt":
            data = compile_h3_prompt(**args).to_dict()
        elif name == "sps_lint_prompt":
            data = lint_h3_prompt(str(args.get("prompt", ""))).to_dict()
        elif name == "sps_generate":
            data = self.engine.submit_job(**args).to_dict()
        elif name == "sps_jobs":
            data = {"jobs": self.engine.list_jobs(status=args.get("status"))}
        elif name == "sps_cancel":
            data = self.engine.cancel_job(str(args["id"])).to_dict()
        else:
            raise KeyError(f"Unknown tool: {name}")

        return {
            "content": [{"type": "text", "text": json.dumps(data, indent=2, ensure_ascii=False)}],
            "structuredContent": data,
            "isError": False,
        }

    def serve(self, stream: TextIO | None = None) -> None:
        inp = stream or sys.stdin
        for raw_line in inp:
            line = raw_line.strip()
            if not line:
                continue
            try:
                parsed = json.loads(line)
            except ValueError:
                self._send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}})
                continue
            if isinstance(parsed, list):
                for item in parsed:
                    if isinstance(item, dict):
                        resp = self.handle_message(item)
                        if resp is not None:
                            self._send(resp)
            elif isinstance(parsed, dict):
                resp = self.handle_message(parsed)
                if resp is not None:
                    self._send(resp)
