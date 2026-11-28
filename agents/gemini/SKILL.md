---
name: sps-freevideo
description: >-
  SPS AI Video Studio (Gemini CLI & Google Antigravity) — Independent Multi-Agent AI Video Production Platform
  compatible with FlashML-org/FreeVideo (VDN-H3). Plan hardware-adaptive local video generations,
  run the Interactive Pre-Flight Decision Gate, compile & lint 6-section H3 screenplays, and
  submit jobs via MCP, OpenAPI HTTP gateway, or CLI.
---

# SPS AI Video Studio (Gemini CLI & Google Antigravity)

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
