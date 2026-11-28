"""Built-in Zero-Dependency Interactive Web Dashboard for SPS AI Video Studio.

Served at GET / when running `python3 -m sps_freevideo.cli serve`.
Provides an interactive Pre-Flight Gate, Hardware Residency Planner,
6-Section H3 Prompt Compiler + Live Linter, and Storyboard Job Runner.
"""

from __future__ import annotations

from . import __brand__, __version__


def render_dashboard_html() -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>{__brand__} v{__version__} — Interactive Studio</title>
  <link rel="icon" type="image/jpeg" href="/assets/sps-studio-icon.jpg" />
  <style>
    :root {{
      --bg: #070b14;
      --panel: #0f1629;
      --border: #1e2942;
      --text: #e6edf7;
      --muted: #8fa1c2;
      --cyan: #00e5ff;
      --violet: #8a2be2;
      --green: #10b981;
      --red: #ef4444;
    }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: radial-gradient(circle at top right, rgba(138,43,226,.16), transparent 45%),
                  radial-gradient(circle at top left, rgba(0,229,255,.12), transparent 40%),
                  var(--bg);
      color: var(--text);
      line-height: 1.5;
    }}
    header {{
      display: flex;
      justify-content: space-between;
      align-items: center;
      padding: 18px 28px;
      border-bottom: 1px solid var(--border);
      background: rgba(7, 11, 20, 0.85);
      backdrop-filter: blur(12px);
      position: sticky;
      top: 0;
      z-index: 10;
    }}
    .brand {{
      display: flex;
      align-items: center;
      gap: 12px;
      font-weight: 700;
      font-size: 1.05rem;
      letter-spacing: 0.02em;
    }}
    .badge {{
      font-size: 0.72rem;
      padding: 3px 9px;
      border-radius: 999px;
      background: rgba(0,229,255,.12);
      border: 1px solid rgba(0,229,255,.35);
      color: var(--cyan);
      font-weight: 600;
    }}
    .auth-bar {{
      display: flex;
      align-items: center;
      gap: 8px;
    }}
    .auth-bar input {{
      width: 220px;
      padding: 6px 10px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: var(--panel);
      color: var(--text);
      font-size: 0.82rem;
    }}
    main {{
      max-width: 1180px;
      margin: 28px auto;
      padding: 0 20px 60px;
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(340px, 1fr));
      gap: 20px;
    }}
    .card {{
      background: rgba(15, 22, 41, 0.9);
      border: 1px solid var(--border);
      border-radius: 14px;
      padding: 20px;
      box-shadow: 0 12px 32px rgba(0,0,0,0.35);
    }}
    .card.wide {{ grid-column: 1 / -1; }}
    h2 {{
      margin: 0 0 12px;
      font-size: 1rem;
      display: flex;
      align-items: center;
      justify-content: space-between;
      color: #fff;
    }}
    label {{
      display: block;
      font-size: 0.78rem;
      color: var(--muted);
      margin: 10px 0 4px;
    }}
    input, select, textarea {{
      width: 100%;
      padding: 9px 11px;
      border-radius: 8px;
      border: 1px solid var(--border);
      background: #0a1020;
      color: var(--text);
      font-size: 0.88rem;
      font-family: inherit;
    }}
    textarea {{ min-height: 92px; resize: vertical; }}
    .row {{ display: grid; grid-template-columns: 1fr 1fr; gap: 10px; }}
    button {{
      margin-top: 14px;
      width: 100%;
      padding: 10px 14px;
      border: none;
      border-radius: 9px;
      background: linear-gradient(135deg, var(--cyan), var(--violet));
      color: #050811;
      font-weight: 700;
      font-size: 0.88rem;
      cursor: pointer;
    }}
    button:hover {{ filter: brightness(1.08); }}
    pre {{
      margin: 14px 0 0;
      padding: 12px;
      border-radius: 9px;
      background: #050811;
      border: 1px solid var(--border);
      color: #b7f5ff;
      font-size: 0.78rem;
      overflow-x: auto;
      max-height: 290px;
      white-space: pre-wrap;
    }}
    .links {{ display: flex; gap: 12px; font-size: 0.8rem; }}
    .links a {{ color: var(--cyan); text-decoration: none; }}
    .links a:hover {{ text-decoration: underline; }}
    footer {{
      text-align: center;
      color: var(--muted);
      font-size: 0.76rem;
      padding: 16px;
      border-top: 1px solid var(--border);
    }}
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <img src="/assets/sps-studio-icon.jpg" alt="SPS AI Video Studio" width="32" height="32" style="border-radius:8px;vertical-align:middle;" />
      <span>{__brand__}</span>
      <span class="badge">v{__version__} · Local Playground</span>
    </div>
    <div class="auth-bar">
      <input id="token" type="password" placeholder="Bearer token (if auth enabled)" />
      <div class="links">
        <a href="/health" target="_blank">/health</a>
        <a href="/openapi.json" target="_blank">/openapi.json</a>
      </div>
    </div>
  </header>

  <main>
    <section class="card wide" style="padding:0;overflow:hidden;">
      <img src="/assets/sps-hero-banner.jpg" alt="{__brand__} Hero Banner" style="display:block;width:100%;max-height:260px;object-fit:cover;" />
    </section>

    <section class="card">
      <h2>1. Hardware Residency Planner <span class="badge">VDN-H3</span></h2>
      <div class="row">
        <div>
          <label>Backend</label>
          <select id="plan-backend">
            <option value="metal">Apple Silicon (Metal/MLX)</option>
            <option value="cuda">NVIDIA CUDA (RTX 30/40/50)</option>
            <option value="cpu-preview">CPU Preview Mode</option>
          </select>
        </div>
        <div>
          <label>Aspect Ratio</label>
          <select id="plan-aspect">
            <option value="9:16">9:16 (Vertical)</option>
            <option value="16:9">16:9 (Widescreen)</option>
            <option value="1:1">1:1 (Square)</option>
          </select>
        </div>
      </div>
      <div class="row">
        <div><label>VRAM / Unified (GiB)</label><input id="plan-vram" type="number" value="16" /></div>
        <div><label>System RAM (GiB)</label><input id="plan-ram" type="number" value="24" /></div>
      </div>
      <div class="row">
        <div><label>Seconds</label><input id="plan-sec" type="number" value="15" /></div>
        <div>
          <label>Quality</label>
          <select id="plan-quality">
            <option value="light">Light</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="max">Max</option>
          </select>
        </div>
      </div>
      <button onclick="runPlan()">Compute Hardware Plan</button>
      <pre id="plan-out">Click "Compute Hardware Plan" to inspect 50-block VRAM/RAM residency...</pre>
    </section>

    <section class="card">
      <h2>2. Storyboard & H3 Generator <span class="badge">Gate + Compiler</span></h2>
      <label>Video Topic / Story Idea</label>
      <textarea id="gen-topic">A street musician in neon Tokyo discovers his guitar controls the rain</textarea>
      <div class="row">
        <div>
          <label>Style Preset</label>
          <select id="gen-style">
            <option value="viral-kinetic">Viral Kinetic</option>
            <option value="cinematic">Cinematic</option>
            <option value="documentary">Documentary</option>
            <option value="anime-illustrated">Anime Illustrated</option>
            <option value="product-demo">Product Demo</option>
          </select>
        </div>
        <div>
          <label>Aspect Ratio</label>
          <select id="gen-aspect">
            <option value="9:16">9:16</option>
            <option value="16:9">16:9</option>
            <option value="1:1">1:1</option>
          </select>
        </div>
      </div>
      <button onclick="runGenerate()">Compile &amp; Create Storyboard Job</button>
      <pre id="gen-out">Ready to compile a 6-section H3 screenplay and queue a storyboard job...</pre>
    </section>

    <section class="card wide">
      <h2>3. Live 5-Fault H3 Prompt Linter <span class="badge">QC Audit</span></h2>
      <label>Paste any H3 Prompt to Audit (negations, missing sections, brand marks, unclosed &lt;d&gt; tags)</label>
      <textarea id="lint-text">subject_definitions:
&lt;Subject 1&gt;: Lone explorer
detailed_description:
no watermark, Netflix logo, &lt;d&gt;unclosed</textarea>
      <button onclick="runLint()">Run 5-Fault Prompt Lint</button>
      <pre id="lint-out">Click "Run 5-Fault Prompt Lint" to score any prompt...</pre>
    </section>
  </main>

  <footer>
    {__brand__} v{__version__} · Independent Apache-2.0 Multi-Agent Studio · Compatible with FlashML-org/FreeVideo (VDN-H3)
  </footer>

  <script>
    function hdrs() {{
      const h = {{ "Content-Type": "application/json", "Accept": "application/json" }};
      const tok = document.getElementById("token").value.trim();
      if (tok) h["Authorization"] = "Bearer " + tok;
      return h;
    }}
    async function callApi(path, body, outId) {{
      const el = document.getElementById(outId);
      el.textContent = "Running...";
      try {{
        const r = await fetch(path, {{ method: "POST", headers: hdrs(), body: JSON.stringify(body) }});
        const j = await r.json();
        el.textContent = JSON.stringify(j, null, 2);
      }} catch (e) {{
        el.textContent = "Error: " + e.message;
      }}
    }}
    function runPlan() {{
      callApi("/v1/plan", {{
        backend: document.getElementById("plan-backend").value,
        aspect: document.getElementById("plan-aspect").value,
        vram_gib: Number(document.getElementById("plan-vram").value),
        ram_gib: Number(document.getElementById("plan-ram").value),
        seconds: Number(document.getElementById("plan-sec").value),
        quality: document.getElementById("plan-quality").value,
        apple_silicon_gen: 5
      }}, "plan-out");
    }}
    function runGenerate() {{
      callApi("/v1/jobs", {{
        topic: document.getElementById("gen-topic").value,
        style: document.getElementById("gen-style").value,
        aspect: document.getElementById("gen-aspect").value,
        seconds: 15
      }}, "gen-out");
    }}
    function runLint() {{
      callApi("/v1/lint-prompt", {{
        prompt: document.getElementById("lint-text").value
      }}, "lint-out");
    }}
  </script>
</body>
</html>
"""
