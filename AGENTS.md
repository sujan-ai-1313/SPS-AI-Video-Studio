# AGENTS.md — SPS AI Video Studio

*Independent Multi-Agent AI Video Production Platform — Compatible with FlashML-org/FreeVideo (VDN-H3).*

This repository is natively structured for autonomous AI agents (**Claude, Gemini, ChatGPT, Grok, Hermes, OpenClaw, Cursor, Codex, Antigravity, Windsurf, Cline, and Roo Code**).

## Quick Agent Entrypoints
- **MCP (Stdio JSON-RPC 2.0):** `python3 -m sps_freevideo.cli mcp` (see `mcp.json`)
- **HTTP + OpenAPI 3.1 Gateway:** `python3 -m sps_freevideo.cli serve --port 8787` (spec at `/openapi.json`)
- **Agent-Specific Manifests & Skills:** `agents/<agent_name>/`
- **Workspace Skill:** `.agents/skills/sps-freevideo/SKILL.md`

## Mandatory Production Protocol
1. Run `sps_status` first.
2. Lock scope via `sps_gate` (length, aspect ratio, quality tier, style preset) before heavy inference.
3. Compute hardware residency & ETA via `sps_plan`.
4. Compile & lint 6-section H3 prompts via `sps_compile_prompt` / `sps_lint_prompt` (zero negation words, valid `[Shot N]` cuts).
5. Submit via `sps_generate` and monitor via `sps_jobs`.
6. When bridging live MiniMax H3 generation, observe all downstream terms in `LICENSE-MINIMAX-H3.txt` and `MODEL_COMPLIANCE.md`.
