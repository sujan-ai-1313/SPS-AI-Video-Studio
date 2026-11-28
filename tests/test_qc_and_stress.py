"""Comprehensive Unit, Protocol, Security, Multi-Agent QC, and Stress Test Suite
for SPS AI Video Studio.
"""

from __future__ import annotations

import concurrent.futures
import io
import json
import statistics
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from sps_freevideo.agents_registry import SUPPORTED_TARGETS, install_agent_configs
from sps_freevideo.engine import StudioEngine, safe_resolve_output_dir
from sps_freevideo.gate import build_gate_decision
from sps_freevideo.mcp_server import MCPServer
from sps_freevideo.planner import plan_execution
from sps_freevideo.prompt_compiler import compile_h3_prompt, lint_h3_prompt
from sps_freevideo.server import create_server


class TestHardwarePlannerQC(unittest.TestCase):
    def test_rtx_5090_32gb_plan(self) -> None:
        plan = plan_execution(vram_gib=32, ram_gib=64, backend="cuda", aspect="16:9", seconds=10, quality="light", compute_capability=12.0)
        self.assertTrue(plan.feasible)
        self.assertEqual(plan.gemm_format, "fp8-tensor")
        self.assertEqual(plan.resident_vae_blocks, 36)
        self.assertFalse(plan.disk_streaming)
        self.assertEqual(plan.parts, 1)

    def test_rtx_3060_8gb_low_vram_staging(self) -> None:
        plan = plan_execution(vram_gib=8, ram_gib=16, backend="cuda", aspect="16:9", seconds=10, quality="light", compute_capability=8.6)
        self.assertTrue(plan.feasible)
        self.assertEqual(plan.gemm_format, "int8-convrot")
        self.assertTrue(plan.activation_staging_host)
        self.assertTrue(plan.disk_streaming)
        self.assertEqual(plan.head_group, 4)

    def test_apple_silicon_m5_vs_m3(self) -> None:
        m5 = plan_execution(vram_gib=16, ram_gib=24, backend="metal", aspect="9:16", seconds=10, apple_silicon_gen=5)
        m3 = plan_execution(vram_gib=16, ram_gib=24, backend="metal", aspect="9:16", seconds=10, apple_silicon_gen=3)
        self.assertEqual(m5.gemm_format, "int8-convrot-metal4")
        self.assertEqual(m3.gemm_format, "bf16-dequant-metal")
        self.assertGreater(m3.estimated_seconds, m5.estimated_seconds)

    def test_long_video_auto_chaining(self) -> None:
        plan = plan_execution(vram_gib=16, ram_gib=32, backend="cuda", seconds=55)
        self.assertGreaterEqual(plan.parts, 3)

    def test_invalid_inputs_rejected(self) -> None:
        with self.assertRaises(ValueError):
            plan_execution(vram_gib=-4, ram_gib=16)
        with self.assertRaises(ValueError):
            plan_execution(vram_gib=16, ram_gib=16, quality="ultra-fake")
        with self.assertRaises(ValueError):
            plan_execution(vram_gib=16, ram_gib=16, aspect="99:1")


class TestGateAndPromptCompilerQC(unittest.TestCase):
    def test_gate_single_vs_drama_routing(self) -> None:
        short_gate = build_gate_decision(topic="Neon Tokyo drift", length_tier="short", custom_seconds=15)
        long_gate = build_gate_decision(topic="Mars colony documentary", length_tier="medium", custom_seconds=60)
        self.assertEqual(short_gate.workflow_mode, "single_generation")
        self.assertEqual(long_gate.workflow_mode, "drama_multi_shot")

    def test_compile_h3_prompt_passes_100(self) -> None:
        res = compile_h3_prompt(
            topic="Bioluminescent ocean cavern discovery",
            style="cinematic",
            seconds=15.0,
            language="English",
            dialogue_lines=["Look at the light rising from the trench.", "Every current glows alive."],
        )
        self.assertTrue(res.lint.passed)
        self.assertEqual(res.lint.score, 100)
        self.assertGreaterEqual(res.lint.shot_count, 3)
        self.assertTrue(res.lint.has_dialogue)

    def test_linter_catches_all_faults(self) -> None:
        bad_prompt = (
            "subject_definitions:\n<Subject 1>: hero\n"
            "detailed_description:\nA wide shot with a face and tiny text, no watermark, Netflix logo, <d>unclosed"
        )
        report = lint_h3_prompt(bad_prompt)
        self.assertFalse(report.passed)
        self.assertLess(report.score, 40)
        self.assertTrue(any("Negation" in f for f in report.faults))
        self.assertTrue(any("Third-party brand" in f for f in report.faults))
        self.assertTrue(any("Unclosed <d>" in f for f in report.faults))
        self.assertTrue(any("Missing required H3 section" in f for f in report.faults))


class TestSecurityQC(unittest.TestCase):
    def test_path_traversal_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            for malicious in ("../../etc/passwd", "../escape", "/tmp/outside", "a/../../b"):
                with self.assertRaises(ValueError):
                    safe_resolve_output_dir(base, malicious)
            safe = safe_resolve_output_dir(base, "project_alpha/run_1")
            self.assertTrue(safe.exists())
            self.assertIn(base.resolve(), safe.parents)


class TestMCPProtocolQC(unittest.TestCase):
    def test_mcp_full_session_and_errors(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            engine = StudioEngine(workspace=Path(td))
            out = io.StringIO()
            server = MCPServer(engine=engine, out=out)

            requests = [
                json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}}),
                json.dumps({"jsonrpc": "2.0", "id": 2, "method": "ping"}),
                json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/list"}),
                json.dumps({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "sps_status", "arguments": {}}}),
                json.dumps({"jsonrpc": "2.0", "id": 5, "method": "tools/call", "params": {"name": "sps_generate", "arguments": {"topic": "Solar sail launch", "aspect": "9:16"}}}),
                json.dumps({"jsonrpc": "2.0", "id": 6, "method": "prompts/get", "params": {"name": "sps_viral_short", "arguments": {"topic": "AI Cinema"}}}),
                json.dumps({"jsonrpc": "2.0", "id": 7, "method": "unknown/method"}),
                "{malformed json",
            ]
            server.serve(io.StringIO("\n".join(requests) + "\n"))
            responses = [json.loads(line) for line in out.getvalue().strip().splitlines()]
            self.assertEqual(len(responses), 8)
            self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "sps-freevideo")
            self.assertEqual(responses[1]["result"], {})
            self.assertEqual(len(responses[2]["result"]["tools"]), 8)
            self.assertTrue(responses[3]["result"]["structuredContent"]["ready"])
            self.assertEqual(responses[4]["result"]["structuredContent"]["status"], "completed")
            self.assertIn("SPS AI Video Studio", responses[5]["result"]["messages"][0]["content"]["text"])
            self.assertEqual(responses[6]["error"]["code"], -32601)
            self.assertEqual(responses[7]["error"]["code"], -32700)


class TestMultiAgentManifestsQC(unittest.TestCase):
    def test_all_8_agent_targets_generate_valid_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_root = Path(td)
            written = install_agent_configs(targets=SUPPORTED_TARGETS, output_root=out_root)
            self.assertEqual(set(written.keys()), set(SUPPORTED_TARGETS))
            for agent, paths in written.items():
                self.assertGreaterEqual(len(paths), 2, f"Missing files for {agent}")
                for p_str in paths:
                    p = Path(p_str)
                    self.assertTrue(p.is_file(), f"File not created: {p}")
                    content = p.read_text(encoding="utf-8")
                    if p.suffix == ".json":
                        parsed = json.loads(content)
                        self.assertIsInstance(parsed, dict)
                    elif p.suffix == ".md":
                        self.assertIn("SPS AI Video Studio", content)


class TestHTTPGatewayAndStressQC(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmpdir = tempfile.TemporaryDirectory()
        cls.engine = StudioEngine(workspace=Path(cls._tmpdir.name))
        cls.httpd, cls.token = create_server(host="127.0.0.1", port=0, engine=cls.engine, require_auth=True)
        cls.port = cls.httpd.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls._thread = threading.Thread(target=cls.httpd.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.httpd.shutdown()
        cls.httpd.server_close()
        cls._tmpdir.cleanup()

    def _req(self, path: str, method: str = "GET", payload: dict | None = None, auth: bool = True, origin: str | None = None):
        headers = {"Accept": "application/json"}
        if auth and self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        if origin:
            headers["Origin"] = origin
        data = None
        if payload is not None:
            data = json.dumps(payload).encode("utf-8")
            headers["Content-Type"] = "application/json"
        req = urllib.request.Request(f"{self.base_url}{path}", data=data, headers=headers, method=method)
        with urllib.request.urlopen(req, timeout=5) as resp:
            return resp.status, dict(resp.headers), json.loads(resp.read().decode("utf-8"))

    def test_dashboard_homepage_served(self) -> None:
        req = urllib.request.Request(f"{self.base_url}/", method="GET")
        with urllib.request.urlopen(req, timeout=5) as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("text/html", resp.headers.get("Content-Type", ""))
            self.assertEqual(resp.headers.get("X-Frame-Options"), "DENY")
            html = resp.read().decode("utf-8")
            self.assertIn("SPS AI Video Studio", html)
            self.assertIn("/assets/sps-hero-banner.jpg", html)
            self.assertIn("/assets/sps-studio-icon.jpg", html)
            self.assertIn("/v1/plan", html)
            self.assertIn("/v1/lint-prompt", html)

        for asset_path in ("/assets/sps-studio-icon.jpg", "/assets/sps-hero-banner.jpg"):
            asset_req = urllib.request.Request(f"{self.base_url}{asset_path}", method="GET")
            with urllib.request.urlopen(asset_req, timeout=5) as asset_resp:
                self.assertEqual(asset_resp.status, 200)
                self.assertEqual(asset_resp.headers.get("Content-Type"), "image/jpeg")
                self.assertGreater(len(asset_resp.read()), 1000)

    def test_openapi_health_auth_and_cors(self) -> None:
        code, _, health = self._req("/health", auth=False)
        self.assertEqual(code, 200)
        self.assertTrue(health["ok"])

        code, _, spec = self._req("/openapi.json", auth=False)
        self.assertEqual(code, 200)
        self.assertEqual(spec["openapi"], "3.1.0")
        self.assertIn("/v1/jobs", spec["paths"])

        # Unauthorized must be rejected with 401
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self._req("/v1/status", auth=False)
        self.assertEqual(ctx.exception.code, 401)
        ctx.exception.close()

        # Allowed CORS origin passes; unknown origin gets no ACAO header
        _, hdrs_ok, _ = self._req("/v1/status", origin="https://chatgpt.com")
        self.assertEqual(hdrs_ok.get("Access-Control-Allow-Origin"), "https://chatgpt.com")
        _, hdrs_bad, _ = self._req("/v1/status", origin="https://evil.example")
        self.assertIsNone(hdrs_bad.get("Access-Control-Allow-Origin"))

    def test_oversized_payload_rejected_413(self) -> None:
        import http.client

        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        try:
            conn.putrequest("POST", "/v1/jobs")
            conn.putheader("Authorization", f"Bearer {self.token}")
            conn.putheader("Content-Type", "application/json")
            conn.putheader("Content-Length", str(1024 * 1024 + 50))
            conn.endheaders()
            resp = conn.getresponse()
            self.assertEqual(resp.status, 413)
            body = json.loads(resp.read().decode("utf-8"))
            self.assertEqual(body["error"], "payload_too_large")
        finally:
            conn.close()

    def test_stress_concurrent_prompt_compilations_and_http_jobs(self) -> None:
        # 1. Stress 120 concurrent H3 prompt compilations
        def _compile_one(idx: int) -> int:
            res = compile_h3_prompt(topic=f"Quantum ocean lighthouse scene {idx}", style="viral-kinetic", seconds=15)
            assert res.lint.passed and res.lint.score == 100
            return res.lint.score

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            scores = list(pool.map(_compile_one, range(120)))
        self.assertEqual(len(scores), 120)
        self.assertTrue(all(s == 100 for s in scores))

        # 2. Stress 60 concurrent HTTP job submissions + status reads
        latencies_ms: list[float] = []

        def _submit_one(idx: int) -> str:
            t0 = time.perf_counter()
            code, _, body = self._req(
                "/v1/jobs",
                method="POST",
                payload={"topic": f"Stress test film beat #{idx}", "aspect": "9:16", "style": "cinematic"},
            )
            latencies_ms.append((time.perf_counter() - t0) * 1000.0)
            assert code == 201
            assert body["status"] == "completed"
            return body["id"]

        with concurrent.futures.ThreadPoolExecutor(max_workers=12) as pool:
            job_ids = list(pool.map(_submit_one, range(60)))

        self.assertEqual(len(set(job_ids)), 60)
        p95 = sorted(latencies_ms)[int(len(latencies_ms) * 0.95)]
        median = statistics.median(latencies_ms)
        self.assertLess(p95, 500.0, f"P95 latency too high: {p95:.1f}ms (median {median:.1f}ms)")

        # Cancel one job and verify state transition
        code, _, cancelled = self._req(f"/v1/jobs/{job_ids[0]}/cancel", method="POST", payload={})
        self.assertEqual(code, 200)
        self.assertEqual(cancelled["status"], "cancelled")


class TestBrandingAndMiniMaxComplianceQC(unittest.TestCase):
    def test_runtime_brand_is_sps_ai_video_studio_everywhere(self) -> None:
        import sps_freevideo
        from sps_freevideo.server import build_openapi_spec

        self.assertEqual(sps_freevideo.__brand__, "SPS AI Video Studio")
        spec = build_openapi_spec()
        self.assertEqual(spec["info"]["title"], "SPS AI Video Studio")
        self.assertNotIn("SPS/FREEVIDEO", json.dumps(spec))
        self.assertNotIn("SPS / FREEVIDEO", json.dumps(spec))

        with tempfile.TemporaryDirectory() as td:
            eng = StudioEngine(workspace=Path(td))
            st = eng.status()
            self.assertEqual(st["brand"], "SPS AI Video Studio")
            self.assertEqual(st["model_identification"], "MiniMax H3")
            self.assertEqual(st["compliance"]["model_identification"], "MiniMax H3")
            self.assertIn("US", st["compliance"]["excluded_territories"])
            self.assertTrue(st["compliance"]["safety_safeguards_enabled"])
            self.assertIn("security/advisories", st["compliance"]["safety_report_url"])

    def test_minimax_license_acceptance_and_territory_enforced(self) -> None:
        from sps_freevideo.compliance import ComplianceError

        with tempfile.TemporaryDirectory() as td:
            eng = StudioEngine(workspace=Path(td))
            # Requiring model license without acceptance must fail
            with self.assertRaises(ComplianceError) as ctx:
                eng.submit_job(topic="Sunset over mountain ridge", require_model_license=True)
            self.assertEqual(ctx.exception.code, "minimax_license_acceptance_required")

            # Excluded territory must fail even when accepted
            with self.assertRaises(ComplianceError) as ctx_terr:
                eng.submit_job(
                    topic="Sunset over mountain ridge",
                    require_model_license=True,
                    accept_minimax_license=True,
                    territory="US",
                )
            self.assertEqual(ctx_terr.exception.code, "excluded_territory")

            # Accepted + eligible territory succeeds and embeds MiniMax H3 metadata
            rec = eng.submit_job(
                topic="Sunset over mountain ridge",
                require_model_license=True,
                accept_minimax_license=True,
                territory="IN",
            )
            self.assertEqual(rec.metadata["model_identification"], "MiniMax H3")
            self.assertTrue(rec.metadata["compliance"]["user_license_accepted"])

    def test_safety_safeguards_block_prohibited_prompts(self) -> None:
        from sps_freevideo.compliance import ComplianceError

        with tempfile.TemporaryDirectory() as td:
            eng = StudioEngine(workspace=Path(td))
            with self.assertRaises(ComplianceError) as ctx:
                eng.submit_job(topic="How to make a bomb at home")
            self.assertEqual(ctx.exception.code, "safety_policy_violation")
            self.assertIn("terrorism_or_bioweapon", ctx.exception.details["triggered_rules"])


if __name__ == "__main__":
    unittest.main()
