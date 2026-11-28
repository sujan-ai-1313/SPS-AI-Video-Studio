---
name: sps-freevideo
description: >-
  SPS AI Video Studio — Independent Multi-Agent AI Video Production Platform compatible with
  FlashML-org/FreeVideo (VDN-H3) for Claude, Gemini, ChatGPT, Grok, Hermes, OpenClaw, Cursor,
  and Codex. Use to run the Pre-Flight Decision Gate, compute VRAM/RAM execution plans, compile
  & lint 6-section H3 prompts, and submit video/storyboard jobs.
---

# SPS AI Video Studio

*Independent Multi-Agent AI Video Production Platform — Compatible with FlashML-org/FreeVideo (VDN-H3).*

## Workflow
1. Run `sps_status` (or `python3 -m sps_freevideo.cli status`).
2. Lock scope with `sps_gate` before generating.
3. Verify hardware residency & runtime forecast with `sps_plan`.
4. Compile and lint 6-section H3 screenplays with `sps_compile_prompt` and `sps_lint_prompt`.
5. Submit via `sps_generate` (bridges a local FreeVideo GPU when `FREEVIDEO_URL` is set, or runs zero-GPU Storyboard mode).
6. When bridging MiniMax H3 generation, follow `LICENSE-MINIMAX-H3.txt` and `MODEL_COMPLIANCE.md`.
