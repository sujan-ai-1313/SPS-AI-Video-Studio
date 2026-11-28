"""Unified CLI for SPS AI Video Studio."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Sequence

from . import __brand__, __version__
from .agents_registry import SUPPORTED_TARGETS, install_agent_configs
from .engine import StudioEngine
from .gate import build_gate_decision
from .mcp_server import MCPServer
from .planner import plan_execution
from .prompt_compiler import compile_h3_prompt, lint_h3_prompt
from .server import create_server


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--workspace", type=Path, default=None, help="Directory for storyboard job artifacts")

    parser = argparse.ArgumentParser(
        prog="sps-freevideo",
        description=f"{__brand__} v{__version__} — Universal Multi-Agent AI Video Studio",
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("status", parents=[common], help="Show studio readiness, hardware, and supported agents")

    p_gate = sub.add_parser("gate", parents=[common], help="Run the Pre-Flight Decision Gate")
    p_gate.add_argument("topic")
    p_gate.add_argument("--length-tier", default="short", choices=["short", "medium", "long", "custom"])
    p_gate.add_argument("--seconds", type=float, default=None)
    p_gate.add_argument("--aspect", default="9:16")
    p_gate.add_argument("--quality", default="light")
    p_gate.add_argument("--style", default="cinematic")
    p_gate.add_argument("--language", default="English")
    p_gate.add_argument("--confirm", action="store_true")

    p_plan = sub.add_parser("plan", help="Compute VDN-H3 hardware execution plan")
    p_plan.add_argument("--vram-gib", type=float, default=16.0)
    p_plan.add_argument("--ram-gib", type=float, default=24.0)
    p_plan.add_argument("--backend", default="cuda", choices=["cuda", "metal", "cpu-preview"])
    p_plan.add_argument("--aspect", default="16:9")
    p_plan.add_argument("--seconds", type=float, default=10.0)
    p_plan.add_argument("--quality", default="light")
    p_plan.add_argument("--apple-silicon-gen", type=int, default=5)

    p_comp = sub.add_parser("compile", help="Compile a 6-section H3 prompt and lint it")
    p_comp.add_argument("topic")
    p_comp.add_argument("--style", default="cinematic")
    p_comp.add_argument("--seconds", type=float, default=15.0)
    p_comp.add_argument("--language", default="English")

    p_lint = sub.add_parser("lint", help="Lint an H3 prompt file (- for stdin)")
    p_lint.add_argument("file")

    p_gen = sub.add_parser("generate", parents=[common], help="Run gate + planner + compiler + submit storyboard job")
    p_gen.add_argument("topic")
    p_gen.add_argument("--length-tier", default="short")
    p_gen.add_argument("--seconds", type=float, default=None)
    p_gen.add_argument("--aspect", default="9:16")
    p_gen.add_argument("--quality", default="light")
    p_gen.add_argument("--style", default="cinematic")
    p_gen.add_argument("--language", default="English")
    p_gen.add_argument("--accept-minimax-license", action="store_true", help="Explicitly accept LICENSE-MINIMAX-H3.txt terms")
    p_gen.add_argument("--territory", default=None, help="Optional ISO country/region code for territorial check")
    p_gen.add_argument("--require-model-license", action="store_true", help="Require MiniMax H3 license acceptance even in standalone mode")

    sub.add_parser("jobs", parents=[common], help="List submitted jobs")
    p_cancel = sub.add_parser("cancel", parents=[common], help="Cancel a job by ID")
    p_cancel.add_argument("id")

    sub.add_parser("mcp", parents=[common], help="Run stdio JSON-RPC 2.0 MCP server")

    p_srv = sub.add_parser("serve", parents=[common], help="Run HTTP REST + OpenAPI 3.1 gateway")
    p_srv.add_argument("--host", default="127.0.0.1")
    p_srv.add_argument("--port", type=int, default=8787)
    p_srv.add_argument("--token", default=None)
    p_srv.add_argument("--no-auth", action="store_true")

    p_inst = sub.add_parser("install-agents", help="Generate configs/skills for AI agents")
    p_inst.add_argument("--all", action="store_true", help="Generate for all supported agents")
    p_inst.add_argument("--targets", default="claude,gemini,chatgpt,grok,hermes,openclaw")
    p_inst.add_argument("--out", type=Path, default=Path("agents"))
    p_inst.add_argument("--server-url", default="http://127.0.0.1:8787")

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    engine = StudioEngine(workspace=args.workspace)

    if args.command == "status":
        print(json.dumps(engine.status(), indent=2))
        return 0
    if args.command == "gate":
        res = build_gate_decision(
            topic=args.topic,
            length_tier=args.length_tier,
            custom_seconds=args.seconds,
            aspect=args.aspect,
            quality=args.quality,
            style=args.style,
            language=args.language,
            user_confirmed=args.confirm,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0
    if args.command == "plan":
        res = plan_execution(
            vram_gib=args.vram_gib,
            ram_gib=args.ram_gib,
            backend=args.backend,
            aspect=args.aspect,
            seconds=args.seconds,
            quality=args.quality,
            apple_silicon_gen=args.apple_silicon_gen,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0
    if args.command == "compile":
        res = compile_h3_prompt(
            topic=args.topic,
            style=args.style,
            seconds=args.seconds,
            language=args.language,
        )
        print(json.dumps(res.to_dict(), indent=2))
        return 0
    if args.command == "lint":
        text = sys.stdin.read() if args.file == "-" else Path(args.file).read_text(encoding="utf-8")
        print(json.dumps(lint_h3_prompt(text).to_dict(), indent=2))
        return 0
    if args.command == "generate":
        rec = engine.submit_job(
            topic=args.topic,
            length_tier=args.length_tier,
            seconds=args.seconds,
            aspect=args.aspect,
            quality=args.quality,
            style=args.style,
            language=args.language,
            accept_minimax_license=args.accept_minimax_license,
            territory=args.territory,
            require_model_license=args.require_model_license,
        )
        print(json.dumps(rec.to_dict(), indent=2))
        return 0
    if args.command == "jobs":
        print(json.dumps({"jobs": engine.list_jobs()}, indent=2))
        return 0
    if args.command == "cancel":
        print(json.dumps(engine.cancel_job(args.id).to_dict(), indent=2))
        return 0
    if args.command == "mcp":
        MCPServer(engine=engine).serve()
        return 0
    if args.command == "serve":
        httpd, tok = create_server(
            host=args.host,
            port=args.port,
            engine=engine,
            token=args.token,
            require_auth=not args.no_auth,
        )
        print(json.dumps({
            "brand": __brand__,
            "listening": f"http://{args.host}:{args.port}",
            "openapi": f"http://{args.host}:{args.port}/openapi.json",
            "auth_required": tok is not None,
            "token": tok,
        }, indent=2), flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            httpd.server_close()
        return 0
    if args.command == "install-agents":
        targets = list(SUPPORTED_TARGETS) if args.all else [t.strip() for t in args.targets.split(",") if t.strip()]
        written = install_agent_configs(targets=targets, output_root=args.out, server_url=args.server_url)
        print(json.dumps({"installed": written}, indent=2))
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
