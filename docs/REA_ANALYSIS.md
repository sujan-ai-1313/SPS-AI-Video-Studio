# REA Reverse-Engineering Analysis: `FlashML-org/FreeVideo`

> Conducted with the **Reverse Engineer Anything (`reverse-engineer-anything`)** evidence-led workflow on `https://github.com/FlashML-org/FreeVideo` (Apache-2.0).

---

## 1. REA Tooling & Scope Note

Per the `reverse-engineer-anything` skill protocol:
1. **REA CLI Diagnostic:** Running `npx -y rea-agents@latest analyze-javascript-application vendor/FreeVideo/web --detail summary --json` verified package acquisition (`rea-agents@6.10.1`) and surfaced an explicit host runtime boundary: `rea-agents@6.10.1` requires Node.js `>=22.23.4`, `>=24.22.1`, or `>=26.12.1` (host currently runs `v24.17.0`).
2. **Evidence-Led Source & Boundary Inspection:** Because `FlashML-org/FreeVideo` is a complete open-source repository (Python + JS/Web frontend), direct source inspection was executed across its runtime, agent, MCP, HTTP API, Apple Silicon Metal, and execution planner layers to separate **observed architecture**, **inferred integration boundaries**, and **actionable product gaps**.

---

## 2. Observed Architecture (`FlashML-org/FreeVideo`)

| Layer | Observed Files | Key Technical Facts |
|---|---|---|
| **Adaptive Execution Planner** | `docs/execution-planning.md`, `freevideo_engine/prediction_cli.py`, `resource_cli.py` | 50 transformer blocks (`432.5 MB/block`, max 44 resident, min 8); 36 VAE blocks (`268.6 MB/block`, 3.25 GiB base); VRAM reserve `2.5%` (0.5–1 GiB); host reserve `5%` (1–4 GiB); `int8` ConvRot on RTX 30/40/50 & Ampere, `FP8` on Ada/Hopper/Blackwell workstation/DC. |
| **Apple Silicon Preview** | `docs/Mac.md`, `freevideo_engine/macos_*.py` | Metal + MLX fused attention kernels; M5+ executes ConvRot `int8` on Metal 4 tensor units; pre-M5 dequantizes to BF16; ~22 min for 10s @ 960×544 on M5 24 GB. |
| **Agent HTTP API** | `freevideo_engine/agent/routes.py` | `/freevideo/agent/v1/*` protected by disk-stored bearer token (`agent/token`, `0o600`), intentionally no browser CORS preflight. |
| **Agent MCP Server** | `freevideo_engine/agent/mcp.py` | Stdio JSON-RPC 2.0 (`2025-06-18`, `2025-03-26`, `2024-11-05`), exposes `freevideo_*` tools with hidden-tool gateway (`freevideo_tool_help` / `freevideo_call`). |
| **Bundled Skill Installer** | `freevideo_engine/agent/skill_install.py`, `agent/skill/freevideo/SKILL.txt` | Installs ONLY to `~/.agents/skills/freevideo` and `~/.claude/skills/freevideo`. Requires 6-section H3 prompt grammar (`subject_definitions:`, `summary:`, `retention_analysis:`, `detailed_description:`, `overall_soundscape:`, `non_diegetic_music:`) and flags 5 generation faults. |

---

## 3. Gaps Identified → Solved by **SPS / FREEVIDEO**

| Gap in Upstream FreeVideo | How **SPS / FREEVIDEO Generation using AI** Solves It |
|---|---|
| **Limited Agent Reach:** Only ships stdio MCP + 2 skill folders (`agents`, `claude`). No native support for ChatGPT, Grok, Hermes, or OpenClaw. | **Universal Multi-Agent Suite:** Ships native configs, OpenAPI 3.1 specs, function-calling schemas, plugins, and `SKILL.md` for **Claude, Gemini, ChatGPT, Grok, Hermes, OpenClaw, Cursor, and Codex** (`install-agents --all`). |
| **No Browser/Cloud Agent Bridge:** Local API blocks CORS and requires reading a local disk token. | **Dual Gateway (`mcp` + `serve`):** Stdio MCP for local IDE/CLI agents + CORS-allowlisted, Bearer-authenticated HTTP/OpenAPI 3.1 gateway for cloud/web agents. |
| **No Pre-Flight Budget Lock:** Agents can accidentally trigger 42-minute renders without locking length/quality/style first. | **SPS Interactive Pre-Flight Decision Gate (`sps_gate`):** Enforces explicit length tier, aspect ratio, quality tier, style preset, and workflow mode (`single_generation` vs `drama_multi_shot`). |
| **Manual H3 Prompt Authoring:** Agents frequently inject negation words (`"no watermark"`, `"without blur"`) or miss required H3 sections. | **6-Section H3 Prompt Compiler & 5-Fault Linter (`sps_compile_prompt`, `sps_lint_prompt`):** Deterministically compiles & scores H3 screenplays before GPU time is spent. |
| **Zero-GPU Lockout:** Cannot run or test workflows without an RTX 30+ GPU or downloaded weights. | **Dual-Mode Execution Engine:** Bridges live FreeVideo GPUs when `FREEVIDEO_URL` is set, and runs full zero-GPU storyboard/planning/dry-run mode anywhere. |
