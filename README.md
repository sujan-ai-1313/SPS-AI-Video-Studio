<div align="center">

<img src="docs/assets/sps-hero-banner.jpg" alt="SPS AI Video Studio — One Local Studio, Every AI Agent, Zero Cloud Fees" width="100%" />

<br />

<h1><img src="docs/assets/sps-studio-icon.jpg" alt="SPS AI Video Studio Icon" width="42" height="42" align="absmiddle" /> SPS AI Video Studio</h1>

### **Independent Multi-Agent AI Video Production Platform**
*Compatible with [FlashML-org/FreeVideo](https://github.com/FlashML-org/FreeVideo) (VDN-H3) · Zero Cloud Video Fees.*

[![License: Apache-2.0](https://img.shields.io/badge/License-Apache--2.0-blue.svg?style=flat-square)](LICENSE)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-3776AB?style=flat-square&logo=python&logoColor=white)](pyproject.toml)
[![MCP Ready](https://img.shields.io/badge/MCP-JSON--RPC%202.0-8A2BE2?style=flat-square)](mcp.json)
[![OpenAPI 3.1](https://img.shields.io/badge/OpenAPI-3.1.0-6BA539?style=flat-square)](agents/chatgpt/openapi.json)
[![Zero Dependencies](https://img.shields.io/badge/Core%20Dependencies-0%20(Stdlib)-00C853?style=flat-square)](pyproject.toml)
[![Agents Supported](https://img.shields.io/badge/Agents-Claude%20%7C%20Gemini%20%7C%20ChatGPT%20%7C%20Grok%20%7C%20Hermes%20%7C%20OpenClaw-FF6B35?style=flat-square)](#-universal-multi-agent-support)

**Turn Claude, Gemini, ChatGPT, Grok, Hermes, OpenClaw, Cursor, and Codex into a local-first AI film director.**  
Independently implemented by **SPS** to integrate with [FlashML-org/FreeVideo](https://github.com/FlashML-org/FreeVideo) (VDN-H3) through its supported interfaces — delivering a **Universal Multi-Agent Gateway**, **Pre-Flight Decision Gate**, **6-Section H3 Screenplay Compiler + 5-Fault Linter**, **MiniMax H3 Runtime Compliance Controls**, and **Zero-GPU Storyboard Mode**.

[Quick Start](#-60-second-quick-start) · [Colab & Kaggle](#-cloud-notebooks-google-colab-ai-pro--free-kaggle) · [Connect Your Agent](#-universal-multi-agent-support) · [Architecture](#-architecture) · [Why SPS AI Video Studio](#-why-sps-ai-video-studio) · [REA Analysis](docs/REA_ANALYSIS.md) · [Model Compliance](MODEL_COMPLIANCE.md) · [Stress & QC Tests](#-verified-stress--qc-benchmarks)

</div>

---

## 🔥 Why SPS AI Video Studio?

Most local AI video engines lock you into one UI, one GPU, or one coding assistant. **SPS AI Video Studio** breaks every wall:

| Capability | Upstream FreeVideo | **SPS AI Video Studio (This Repo)** |
|---|:---:|:---:|
| **Claude Code & Claude Desktop (MCP)** | ✅ | ✅ **Native MCP + `SKILL.md`** |
| **Gemini CLI & Google Antigravity** | ⚠️ Partial | ✅ **Native `.agents/skills/` + MCP** |
| **ChatGPT (Custom GPT Actions)** | ❌ | ✅ **Auto-generated OpenAPI 3.1 + CORS Gateway** |
| **Grok (xAI Function Calling)** | ❌ | ✅ **Native `grok_tools.json` + System Prompt** |
| **Hermes (Nous Research Agent)** | ❌ | ✅ **Native `<tool_call>` Schema + `SKILL.md`** |
| **OpenClaw** | ❌ | ✅ **Native `openclaw.plugin.json` + `SKILL.md`** |
| **Cursor, Codex, Windsurf, Cline, Roo** | ⚠️ Partial | ✅ **Universal `mcp.json` + `AGENTS.md`** |
| **Pre-Flight Decision Gate** | ❌ | ✅ **Locks length, aspect, quality & style before GPU burn** |
| **6-Section H3 Prompt Compiler & Linter** | ❌ Manual | ✅ **Auto-compiles `[Shot N]` + catches all 5 H3 faults** |
| **Zero-GPU Laptop / CI Mode** | ❌ Fails | ✅ **Instant Storyboard + Hardware Residency Planner** |
| **Core Python Dependencies** | Heavy stack | ✅ **0 external deps (100% Python stdlib)** |

---

## ⚡ 60-Second Quick Start

```bash
git clone https://github.com/sujan-ai-1313/SPS-AI-Video-Studio.git
cd SPS-AI-Video-Studio

# 1. Check local hardware & agent readiness
python3 -m sps_freevideo.cli status

# 2. Compute VDN-H3 50-block VRAM/RAM residency for your GPU or Apple Silicon Mac
python3 -m sps_freevideo.cli plan --vram-gib 16 --ram-gib 32 --backend cuda --aspect 9:16 --seconds 15
python3 -m sps_freevideo.cli plan --vram-gib 16 --ram-gib 24 --backend metal --apple-silicon-gen 5 --seconds 10

# 3. Compile, lint, and generate a validated 6-section H3 storyboard
python3 -m sps_freevideo.cli generate "A lone astronaut discovers a neon coral reef under Europa's ice" \
  --aspect 9:16 --style cinematic --seconds 15

# 4. Launch the Built-in Interactive Web Playground + OpenAPI 3.1 Gateway (http://127.0.0.1:8787)
python3 -m sps_freevideo.cli serve --host 127.0.0.1 --port 8787

# 5. Generate configs for ALL AI agents in one command
python3 -m sps_freevideo.cli install-agents --all --out ./agents
```

> **Live GPU Mode:** Have [FlashML-org/FreeVideo](https://github.com/FlashML-org/FreeVideo) running locally? Set `FREEVIDEO_URL=http://127.0.0.1:8188` and `FREEVIDEO_TOKEN_FILE=/path/to/FreeVideo/agent/token` — **SPS AI Video Studio** automatically detects and bridges to your live VDN-H3 GPU! *(Note: MiniMax H3 generation is governed by [`LICENSE-MINIMAX-H3.txt`](LICENSE-MINIMAX-H3.txt) — see [`MODEL_COMPLIANCE.md`](MODEL_COMPLIANCE.md).)*

---

## ☁️ Cloud Notebooks (Google Colab AI Pro & Free Kaggle)

Don't have a local GPU? Run **SPS AI Video Studio** directly in **Google Colab (AI Pro — L4 24 GB / A100 40–80 GB)** or **Free Kaggle Notebooks** with an instant HTTPS OpenAPI 3.1 tunnel for ChatGPT, Grok, Hermes, and OpenClaw:

| Platform | Plan | GPU | SPS Studio (Gate, Planner, Compiler, Gateway) | Live VDN-H3 Bridge |
|---|---|---|:---:|:---:|
| **Google Colab** | **AI Pro / Pro+** | L4 (24 GB, SM 8.9) · A100 (40/80 GB, SM 8.0) | ✅ Full | ✅ Supported (SM ≥ 8.0) |
| **Kaggle** | **Free (30 hrs/wk)** | CPU / T4 ×2 (SM 7.5) | ✅ Full | ❌ T4 is SM < 8.0 (Storyboard/Gateway mode) |

```python
# Paste into a Google Colab (L4/A100) or Free Kaggle cell:
!git clone https://github.com/sujan-ai-1313/SPS-AI-Video-Studio.git
%cd SPS-AI-Video-Studio
!python3 -m sps_freevideo.cli status
!python3 -m sps_freevideo.cli generate "Neon rain over Tokyo" --aspect 9:16 --style viral-kinetic --seconds 15
```

👉 **Full step-by-step cells, Cloudflare HTTPS tunnel config for ChatGPT/Grok/Hermes/OpenClaw, and Drive persistence:** [**`docs/COLAB_AND_KAGGLE.md`**](docs/COLAB_AND_KAGGLE.md)

---

## 🤖 Universal Multi-Agent Support

Every major AI agent gets a **first-class, copy-paste-ready integration** inside [`agents/`](agents/):

### 1. Claude (Claude Code & Claude Desktop)
Add [`agents/claude/claude_desktop_mcp.json`](agents/claude/claude_desktop_mcp.json) to your MCP config and copy [`agents/claude/SKILL.md`](agents/claude/SKILL.md) to `~/.claude/skills/sps-freevideo/SKILL.md`:
```json
{
  "mcpServers": {
    "sps-freevideo": {
      "command": "python3",
      "args": ["-m", "sps_freevideo.cli", "mcp"]
    }
  }
}
```

### 2. Gemini (Gemini CLI & Google Antigravity)
Antigravity and Gemini CLI automatically discover [`.agents/skills/sps-freevideo/SKILL.md`](.agents/skills/sps-freevideo/SKILL.md) and [`agents/gemini/gemini_mcp.json`](agents/gemini/gemini_mcp.json).

### 3. ChatGPT (Custom GPT Actions & OpenAI Agents SDK)
Start the authenticated HTTP + OpenAPI 3.1 gateway:
```bash
python3 -m sps_freevideo.cli serve --host 127.0.0.1 --port 8787
```
Import [`agents/chatgpt/openapi.json`](agents/chatgpt/openapi.json) (or live `http://127.0.0.1:8787/openapi.json`) into Custom GPT Actions with Bearer auth and paste [`agents/chatgpt/gpt_instructions.md`](agents/chatgpt/gpt_instructions.md).

### 4. Grok (xAI Function Calling)
Pass [`agents/grok/grok_tools.json`](agents/grok/grok_tools.json) in your xAI `tools` payload and point tool executions to `http://127.0.0.1:8787/v1/*` (see [`agents/grok/grok_system_prompt.md`](agents/grok/grok_system_prompt.md)).

### 5. Hermes (Nous Research / Hermes Agent)
Load [`agents/hermes/hermes_tools.json`](agents/hermes/hermes_tools.json) and [`agents/hermes/SKILL.md`](agents/hermes/SKILL.md) for `<tool_call>` execution via MCP or HTTP.

### 6. OpenClaw
Register [`agents/openclaw/openclaw.plugin.json`](agents/openclaw/openclaw.plugin.json) and [`agents/openclaw/SKILL.md`](agents/openclaw/SKILL.md) directly in your OpenClaw plugins directory.

### 7. Cursor, Codex, Windsurf, Cline & Roo Code
Use [`mcp.json`](mcp.json) + [`AGENTS.md`](AGENTS.md) or the dedicated folders in `agents/cursor/` and `agents/codex/`.

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Agents["Universal AI Agents"]
        CL["Claude Code / Desktop"]
        GM["Gemini / Antigravity"]
        CG["ChatGPT Actions"]
        GK["Grok (xAI)"]
        HM["Hermes Agent"]
        OC["OpenClaw"]
        CR["Cursor / Codex"]
    end

    subgraph Gateways["SPS AI Video Studio Gateways"]
        MCP["Stdio MCP Server\n(JSON-RPC 2.0)"]
        HTTP["HTTP REST + OpenAPI 3.1\n(Bearer + CORS Guard)"]
    end

    subgraph Core["SPS Studio Core (Zero-Dep Python)"]
        GATE["Pre-Flight Decision Gate\n(Length / Aspect / Style)"]
        PLAN["VDN-H3 Hardware Planner\n(50 Blocks + 36 VAE)"]
        COMP["6-Section H3 Compiler\n+ 5-Fault Linter"]
        ENG["Dual-Mode Studio Engine"]
    end

    subgraph Runtime["Execution Backends"]
        FV["Live FreeVideo GPU\n(NVIDIA RTX 30/40/50 / Apple M5)"]
        SB["Zero-GPU Storyboard\n& Preview Mode"]
    end

    CL & GM & CR & OC --> MCP
    CG & GK & HM & OC --> HTTP
    MCP & HTTP --> GATE --> PLAN --> COMP --> ENG
    ENG --> FV
    ENG --> SB
```

---

## 🧠 Signature SPS Features

1. **Interactive Pre-Flight Decision Gate (`sps_gate`):** Stops agents from burning 40+ GPU minutes on unconfirmed prompts. Locks `length_tier` (`short` / `medium` / `long` / `custom`), `aspect` (`9:16`, `16:9`, `1:1`, `4:3`, `21:9`), `quality` (`light` / `medium` / `high` / `max`), `style`, and automatically selects `single_generation` (≤20s) vs `drama_multi_shot` (>20s).
2. **Hardware-Adaptive VDN-H3 Execution Planner (`sps_plan`):** Models FreeVideo's exact 50-block transformer residency (`432.5 MB/block`), 36-block VAE residency (`268.6 MB/block`), `int8` ConvRot vs `FP8` vs Apple Silicon M5 Metal 4 tensor units, disk streaming detection, and calibrated runtime forecasts.
3. **6-Section H3 Prompt Compiler & 5-Fault Linter (`sps_compile_prompt` / `sps_lint_prompt`):** Compiles any idea into FreeVideo's exact 6-section H3 format (`subject_definitions:`, `summary:`, `retention_analysis:`, `detailed_description:` with `[Shot N]` cuts & `(S1) <d>[Lang] ...</d>`, `overall_soundscape:`, `non_diegetic_music:`) and rejects negation words, third-party marks, unclosed dialogue tags, or missing sections before rendering.
4. **Hardened Security by Default:** Loopback-only default bind, constant-time Bearer token comparison (`hmac.compare_digest`), strict origin CORS allowlist, 1 MiB payload cap (`HTTP 413`), and path-traversal jail on all output artifacts.

---

## 🧪 Verified Stress & QC Benchmarks

Run the complete unit, protocol, security, multi-agent manifest, and high-concurrency stress suite yourself:

```bash
python3 -m unittest discover -s tests -v
```

- **Unit & Domain QC:** Hardware planner (NVIDIA 8–32 GB, Apple Silicon M1–M5, CPU preview), Pre-Flight Gate, 6-Section Compiler & 5-Fault Linter.
- **MCP JSON-RPC 2.0 QC:** Full handshake, tool discovery, all 8 tools, prompts, batch requests, and error codes (`-32700`, `-32601`, `-32602`).
- **HTTP & OpenAPI 3.1 QC:** Schema validation, Bearer auth enforcement (`401`), CORS allowlist enforcement, oversized body rejection (`413`), full job lifecycle.
- **Security QC:** Path traversal blocking (`../../etc/passwd`, absolute paths) and injection resilience.
- **Concurrency Stress Test:** 120 parallel prompt compilations + 60 concurrent multi-threaded HTTP job submissions with zero errors and sub-5ms median latency.

---

## 📜 License, Attribution & Model Compliance

- **Code:** Independently implemented Python project developed by **SPS**, released under the [Apache License 2.0](LICENSE). It integrates with FlashML-org/FreeVideo through its supported interfaces and does not redistribute upstream source code, binaries, or model weights.
- **Upstream Attribution & Non-Affiliation (Apache-2.0 §6):** Compatible with [FlashML-org/FreeVideo](https://github.com/FlashML-org/FreeVideo) (Apache-2.0) and [OpenVDN / Video DeltaNet](https://openvdn.github.io/). Not affiliated with, sponsored by, or endorsed by FlashML-org, OpenVDN, or MiniMax. See [`NOTICE`](NOTICE) and [`docs/REA_ANALYSIS.md`](docs/REA_ANALYSIS.md).
- **MiniMax H3 Model License & Downstream Compliance:** No model weights are distributed in this repository. When bridged to a local FreeVideo runtime, MiniMax H3 / VDN-H3 usage and any downstream products or services are governed by the full **[MiniMax H3 Community License Agreement](LICENSE-MINIMAX-H3.txt)** (including territorial exclusions for the US, UK, EU, and South Korea, commercial UI attribution, $20M annual revenue authorization threshold, and safety/reporting obligations). See [`MODEL_COMPLIANCE.md`](MODEL_COMPLIANCE.md) for the compliance summary.

---

<div align="center">
  <b>Built with ❤️ by SPS — Star ⭐ this repo if your AI agents now direct movies locally!</b>
</div>
