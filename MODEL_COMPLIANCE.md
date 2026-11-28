# Model License & Downstream Compliance (`MiniMax H3`)

**SPS AI Video Studio** is an independently implemented Python platform developed by **SPS** under the [Apache License 2.0](LICENSE). It integrates with `FlashML-org/FreeVideo` through its supported interfaces and **does not include, bundle, or redistribute** any upstream source code, binaries, or MiniMax H3 / VDN-H3 model weights.

When you connect **SPS AI Video Studio** to a local `FlashML-org/FreeVideo` runtime to generate media using **MiniMax H3 / VDN-H3**, your use and any downstream products or services are subject to the full **[MiniMax H3 Community License Agreement](LICENSE-MINIMAX-H3.txt)**.

---

## Required Distribution NOTICE Text

Per Section III.4 of [`LICENSE-MINIMAX-H3.txt`](LICENSE-MINIMAX-H3.txt), distributions to third parties (other than hosted services) where MiniMax H3 distribution conditions apply must accompany a `NOTICE` file containing:

> `MiniMax H3 is licensed under the MiniMax H3 Community License Agreement, Copyright © 2026 MiniMax. All Rights Reserved.`

---

## Runtime Compliance Controls Implemented in `sps_freevideo/compliance.py`

1. **Model Identification (`MiniMax H3`):**
   - `StudioEngine.status()` and every `JobRecord.metadata` payload emit `model_identification: "MiniMax H3"` and a structured `compliance` block (`display_notice: "Powered by MiniMax H3"` when live bridge mode is active).
2. **Enforceable Downstream User Acceptance:**
   - Live FreeVideo / MiniMax H3 bridge generation (or any call with `require_model_license=True`) is **blocked by default** (`ComplianceError` / HTTP `451 Unavailable For Legal Reasons` / MCP error `-32045`) until the user explicitly accepts `LICENSE-MINIMAX-H3.txt` via:
     - API/MCP parameter `accept_minimax_license: true`,
     - CLI flag `--accept-minimax-license`, or
     - Environment variable `SPS_ACCEPT_MINIMAX_H3_LICENSE=1`.
3. **Territorial Restriction Disclosure & Check:**
   - Excluded territories (**United States (`US`), United Kingdom (`UK`), European Union (`EU`), and South Korea (`KR`)**) are disclosed in `status()`, `JobRecord.metadata`, and `ComplianceError` payloads. Passing an excluded `territory` code blocks generation with `excluded_territory`.
4. **Safety Safeguards, Prohibited-Use Enforcement & Reporting Mechanism:**
   - Every generation request passes through `enforce_prompt_safety()` before compilation or submission, blocking baseline prohibited categories (CSAM/minor exploitation, self-harm instruction, terrorism/explosives/bioweapons, non-consensual deepfakes).
   - A reporting mechanism URL is returned in all status, job metadata, and error responses:
     `https://github.com/sujan-ai-1313/SPS-AI-Video-Studio/security/advisories/new`
5. **Commercial Revenue Threshold & UI Attribution:**
   - Commercial products or services utilizing MiniMax H3 must prominently display **"MiniMax H3"** in their user interface and obtain prior written authorization from MiniMax (`api@minimax.io`) if annual revenue exceeds **$20 million USD**.

> *Operational Disclaimer: These runtime controls implement technical safeguards and operational disclosures; they do not constitute formal legal advice. Operators deploying commercial or hosted services must obtain independent legal review of [`LICENSE-MINIMAX-H3.txt`](LICENSE-MINIMAX-H3.txt).*
