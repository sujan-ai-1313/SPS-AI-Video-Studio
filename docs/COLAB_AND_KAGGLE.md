# ☁️ Cloud Notebook Setup: Google Colab (AI Pro) & Free Kaggle

Run **SPS AI Video Studio** in the cloud with zero local GPU required — complete with **HTTP + OpenAPI 3.1 gateway tunneling** for **ChatGPT Custom GPT Actions, Grok, Hermes, OpenClaw**, and remote clients.

---

## 1. GPU Compatibility Matrix (Important!)

| Platform | Plan | GPU Options | CUDA Compute (SM) | SPS Studio (Planner, Gate, Compiler, MCP/HTTP) | Live VDN-H3 Video Diffusion Bridge |
|---|---|---|---|---|---|
| **Google Colab** | **AI Pro / Pro+** | **NVIDIA L4 (24 GB)** · **A100 (40/80 GB)** | **SM 8.9 / SM 8.0** | ✅ Full Support | ✅ **Supported** (Ampere/Ada SM ≥ 8.0) |
| **Google Colab** | Free | NVIDIA T4 (15 GB) / CPU | SM 7.5 / CPU | ✅ Full Support | ❌ T4 is Turing SM 7.5 (VDN-H3 requires SM ≥ 8.0) |
| **Kaggle Notebooks** | **Free (30 hrs/wk)** | **NVIDIA T4 ×2 (16 GB ×2)** · P100 (16 GB) / CPU | SM 7.5 / SM 6.0 | ✅ Full Support | ❌ T4/P100 are SM < 8.0 (use Storyboard/Planner/Gateway mode) |

> **Compliance Reminder:** If you enable the live MiniMax H3 / VDN-H3 runtime on Colab L4/A100, review [`MODEL_COMPLIANCE.md`](../MODEL_COMPLIANCE.md) and [`LICENSE-MINIMAX-H3.txt`](../LICENSE-MINIMAX-H3.txt) (territorial exclusions apply in the US, UK, EU, and South Korea; verify your Colab VM region before running model weights).

---

## 2. Google Colab Setup (AI Pro — L4 24 GB / A100 40–80 GB)

### Step 1: Select Your Runtime
1. Open [colab.research.google.com](https://colab.research.google.com/) → **New Notebook**.
2. Go to **Runtime → Change runtime type** → select **L4 GPU** (24 GB VRAM, best value on AI Pro) or **A100 GPU** (40/80 GB VRAM) → **High-RAM** → **Save**.

### Step 2: Clone & Verify SPS AI Video Studio (Cell 1)
```python
!git clone https://github.com/sujan-ai-1313/SPS-AI-Video-Studio.git
%cd /content/SPS-AI-Video-Studio

# Check GPU & Studio status
!nvidia-smi --query-gpu=name,memory.total,compute_cap --format=csv
!python3 -m sps_freevideo.cli status
```

### Step 3: Run Hardware Plan, Pre-Flight Gate & Storyboard Compilation (Cell 2)
```python
# Plan for Colab L4 (24 GB VRAM / 53 GB RAM) — change --vram-gib to 40 or 80 for A100
!python3 -m sps_freevideo.cli plan \
  --vram-gib 24 --ram-gib 53 --backend cuda --aspect 9:16 --seconds 15 --quality medium

# Lock Pre-Flight Gate & generate validated 6-section H3 storyboard
!python3 -m sps_freevideo.cli generate \
  "A cyberpunk street violinist in Neo-Tokyo whose music freezes falling rain in midair" \
  --aspect 9:16 --style viral-kinetic --seconds 15 --workspace /content/sps_runs
```

### Step 4: Expose the Authenticated OpenAPI 3.1 Gateway to ChatGPT, Grok, Hermes & OpenClaw (Cell 3)
Uses a free **Cloudflare Quick Tunnel** (`cloudflared`, no account or credit card required):
```python
import os, secrets, subprocess, time, re

# 1. Install cloudflared binary
!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /usr/local/bin/cloudflared
!chmod +x /usr/local/bin/cloudflared

# 2. Generate a strong Bearer token & start SPS HTTP + OpenAPI 3.1 Gateway
TOKEN = secrets.token_urlsafe(24)
env = {**os.environ, "PYTHONPATH": "/content/SPS-AI-Video-Studio"}
server_proc = subprocess.Popen(
    ["python3", "-m", "sps_freevideo.cli", "serve", "--host", "127.0.0.1", "--port", "8787", "--token", TOKEN],
    env=env,
)
time.sleep(2)

# 3. Start HTTPS tunnel and print your public OpenAPI URL + Bearer token
tunnel_proc = subprocess.Popen(
    ["cloudflared", "tunnel", "--url", "http://127.0.0.1:8787"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
)
for line in tunnel_proc.stdout:
    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
    if m:
        public_url = m.group(0)
        print("✅ SPS AI Video Studio Gateway LIVE!")
        print(f"   Base URL:    {public_url}")
        print(f"   OpenAPI 3.1: {public_url}/openapi.json")
        print(f"   Bearer Auth: {TOKEN}")
        break
```
- **ChatGPT Custom GPT Actions:** Paste `https://<your-tunnel>.trycloudflare.com/openapi.json` into **Import from URL**, set **Authentication → API Key → Bearer**, and paste `TOKEN`.
- **Grok / Hermes / OpenClaw:** Point tool calls to `https://<your-tunnel>.trycloudflare.com/v1/*` with header `Authorization: Bearer <TOKEN>`.

### Step 5 (Optional — Colab AI Pro L4/A100 Only): Bridge Live FreeVideo VDN-H3 GPU
> Only run this cell if you are on an **L4 / A100** (SM ≥ 8.0) and your region complies with [`MODEL_COMPLIANCE.md`](../MODEL_COMPLIANCE.md).
```python
# Mount Google Drive to cache weights across sessions (optional)
from google.colab import drive
drive.mount('/content/drive')

# Install compatible FreeVideo runtime (in a separate folder)
!git clone https://github.com/FlashML-org/FreeVideo.git /content/FreeVideo
# Follow FreeVideo's Linux setup inside /content/FreeVideo, then point SPS AI Video Studio to it:
import os
os.environ["FREEVIDEO_URL"] = "http://127.0.0.1:8188"
os.environ["FREEVIDEO_TOKEN_FILE"] = "/content/FreeVideo/agent/token"
!python3 -m sps_freevideo.cli status
```

---

## 3. Kaggle Notebook Setup (100% Free — 30 hrs/week)

Kaggle gives you **free persistent notebooks** (CPU or T4 ×2) with zero billing setup — ideal for running **SPS AI Video Studio's** Pre-Flight Gate, Hardware Planner, 6-Section H3 Prompt Compiler + 5-Fault Linter, Multi-Agent Config Generator, and Authenticated OpenAPI 3.1 Gateway.

### Step 1: Configure Notebook Settings
1. Go to [kaggle.com/code](https://www.kaggle.com/code) → **New Notebook**.
2. In the right sidebar (**Session options**):
   - **Internet:** Toggle **ON** *(required to `git clone` and optionally tunnel)*.
   - **Accelerator:** **None (CPU)** for instant zero-quota runs, or **GPU T4 x2** if running auxiliary local tools.

### Step 2: Clone, Verify & Generate Storyboards (Cell 1)
```python
!git clone https://github.com/sujan-ai-1313/SPS-AI-Video-Studio.git /kaggle/working/SPS-AI-Video-Studio
%cd /kaggle/working/SPS-AI-Video-Studio

# Verify everything passes in Kaggle's environment
!python3 -m unittest discover -s tests -v

# Check studio status
!python3 -m sps_freevideo.cli status
```

### Step 3: Run Pre-Flight Gate, Prompt Compiler & Export All 8 Agent Packs (Cell 2)
```python
# Generate a validated storyboard into /kaggle/working/outputs (auto-saved as Notebook Output!)
!python3 -m sps_freevideo.cli generate \
  "A minimalist sci-fi explainer on how quantum computers fold proteins" \
  --aspect 16:9 --style documentary --seconds 20 --workspace /kaggle/working/outputs

# Export ready-to-download configs for Claude, Gemini, ChatGPT, Grok, Hermes, OpenClaw, Cursor & Codex
!python3 -m sps_freevideo.cli install-agents --all --out /kaggle/working/outputs/agents
!ls -la /kaggle/working/outputs
```

### Step 4 (Optional): Expose Kaggle Gateway via Cloudflare Quick Tunnel (Cell 3)
```python
import os, secrets, subprocess, time, re

!wget -q https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-linux-amd64 -O /tmp/cloudflared
!chmod +x /tmp/cloudflared

TOKEN = secrets.token_urlsafe(24)
env = {**os.environ, "PYTHONPATH": "/kaggle/working/SPS-AI-Video-Studio"}
server_proc = subprocess.Popen(
    ["python3", "-m", "sps_freevideo.cli", "serve", "--host", "127.0.0.1", "--port", "8787", "--token", TOKEN],
    env=env,
)
time.sleep(2)

tunnel_proc = subprocess.Popen(
    ["/tmp/cloudflared", "tunnel", "--url", "http://127.0.0.1:8787"],
    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
)
for line in tunnel_proc.stdout:
    m = re.search(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com", line)
    if m:
        print(f"✅ Kaggle SPS Gateway LIVE: {m.group(0)}/openapi.json")
        print(f"🔐 Bearer Token: {TOKEN}")
        break
```

---

## 4. Security Best Practices on Cloud Notebooks
- **Never commit or share your printed Bearer `TOKEN`** in public notebooks — always generate it dynamically with `secrets.token_urlsafe(24)` at runtime.
- **Stop your runtime** when finished (`Runtime → Disconnect and delete runtime` in Colab, or **Stop Session** in Kaggle) to close the tunnel and save compute units.
- **Keep outputs in Drive / `/kaggle/working/`** so compiled H3 storyboards and agent packs persist after session reset.
