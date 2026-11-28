"""Local HTTP REST + OpenAPI 3.1 Gateway for SPS AI Video Studio.

Designed for browser and cloud AI agents that speak OpenAPI / REST tool calls:
  - ChatGPT Custom GPT Actions (/openapi.json)
  - Grok (xAI) function calling
  - Hermes (Nous Research) tool bridge
  - OpenClaw HTTP skill endpoints
  - Any OpenAI-compatible / LangChain / CrewAI / curl client

Security features:
  - Loopback binding by default (127.0.0.1)
  - Constant-time Bearer token verification (optional --no-auth for local dev)
  - Strict 1 MiB request body cap (returns HTTP 413)
  - Strict CORS allowlist for known agent origins
"""

from __future__ import annotations

import hmac
import json
import secrets
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from . import __brand__, __version__
from .compliance import ComplianceError
from .dashboard import render_dashboard_html
from .engine import StudioEngine
from .gate import build_gate_decision
from .planner import plan_execution
from .prompt_compiler import compile_h3_prompt, lint_h3_prompt

MAX_BODY_BYTES = 1024 * 1024  # 1 MiB

ALLOWED_ORIGINS = frozenset({
    "https://chatgpt.com",
    "https://chat.openai.com",
    "https://claude.ai",
    "https://gemini.google.com",
    "https://grok.com",
    "https://x.com",
    "http://localhost:3000",
    "http://127.0.0.1:3000",
})


def build_openapi_spec(server_url: str = "http://127.0.0.1:8787") -> dict[str, Any]:
    """Generate a valid OpenAPI 3.1.0 schema for ChatGPT Actions, Grok, Hermes & OpenClaw."""
    return {
        "openapi": "3.1.0",
        "info": {
            "title": __brand__,
            "version": __version__,
            "description": (
                "Universal Multi-Agent AI Video Generation Studio & Hardware-Adaptive VDN-H3 Bridge. "
                "Accessible from ChatGPT, Claude, Gemini, Grok, Hermes, OpenClaw, Cursor, and Codex."
            ),
            "license": {"name": "Apache-2.0", "url": "https://www.apache.org/licenses/LICENSE-2.0"},
        },
        "servers": [{"url": server_url, "description": "Local SPS AI Video Studio Gateway"}],
        "components": {
            "securitySchemes": {
                "bearerAuth": {"type": "http", "scheme": "bearer"}
            }
        },
        "security": [{"bearerAuth": []}],
        "paths": {
            "/health": {
                "get": {
                    "operationId": "getHealth",
                    "summary": "Health check",
                    "security": [],
                    "responses": {"200": {"description": "Gateway is healthy"}},
                }
            },
            "/v1/status": {
                "get": {
                    "operationId": "getStudioStatus",
                    "summary": "Get hardware capabilities, bridge status, and supported agents",
                    "responses": {"200": {"description": "Studio status JSON"}},
                }
            },
            "/v1/gate": {
                "post": {
                    "operationId": "runDecisionGate",
                    "summary": "Lock pre-flight video length, aspect ratio, quality tier, and style preset",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["topic"],
                                    "properties": {
                                        "topic": {"type": "string"},
                                        "length_tier": {"type": "string", "enum": ["short", "medium", "long", "custom"]},
                                        "custom_seconds": {"type": "number"},
                                        "aspect": {"type": "string", "enum": ["9:16", "16:9", "1:1", "4:3", "21:9"]},
                                        "quality": {"type": "string", "enum": ["light", "medium", "high", "max"]},
                                        "style": {"type": "string", "enum": ["cinematic", "viral-kinetic", "documentary", "anime-illustrated", "product-demo"]},
                                        "language": {"type": "string"},
                                        "user_confirmed": {"type": "boolean"},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Locked GateDecision JSON"}},
                }
            },
            "/v1/plan": {
                "post": {
                    "operationId": "planHardwareExecution",
                    "summary": "Compute VDN-H3 50-block VRAM/RAM residency and runtime forecast",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "vram_gib": {"type": "number", "default": 16},
                                        "ram_gib": {"type": "number", "default": 24},
                                        "backend": {"type": "string", "enum": ["cuda", "metal", "cpu-preview"]},
                                        "aspect": {"type": "string"},
                                        "seconds": {"type": "number"},
                                        "quality": {"type": "string"},
                                        "apple_silicon_gen": {"type": "integer"},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Hardware ExecutionPlan JSON"}},
                }
            },
            "/v1/compile-prompt": {
                "post": {
                    "operationId": "compileH3Prompt",
                    "summary": "Compile an idea into a 6-section H3 screenplay and run 5-fault linting",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["topic"],
                                    "properties": {
                                        "topic": {"type": "string"},
                                        "style": {"type": "string"},
                                        "seconds": {"type": "number"},
                                        "language": {"type": "string"},
                                        "subjects": {"type": "array", "items": {"type": "string"}},
                                        "dialogue_lines": {"type": "array", "items": {"type": "string"}},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "Compiled H3 prompt and lint report"}},
                }
            },
            "/v1/lint-prompt": {
                "post": {
                    "operationId": "lintH3Prompt",
                    "summary": "Lint an H3 prompt against structure and 5 known generation faults",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["prompt"],
                                    "properties": {"prompt": {"type": "string"}},
                                }
                            }
                        },
                    },
                    "responses": {"200": {"description": "LintReport JSON"}},
                }
            },
            "/v1/jobs": {
                "get": {
                    "operationId": "listJobs",
                    "summary": "List submitted video/storyboard jobs",
                    "responses": {"200": {"description": "List of JobRecord objects"}},
                },
                "post": {
                    "operationId": "createVideoJob",
                    "summary": "Submit a video/storyboard generation job",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "required": ["topic"],
                                    "properties": {
                                        "topic": {"type": "string"},
                                        "length_tier": {"type": "string"},
                                        "seconds": {"type": "number"},
                                        "aspect": {"type": "string"},
                                        "quality": {"type": "string"},
                                        "style": {"type": "string"},
                                        "language": {"type": "string"},
                                        "subjects": {"type": "array", "items": {"type": "string"}},
                                        "dialogue_lines": {"type": "array", "items": {"type": "string"}},
                                        "accept_minimax_license": {"type": "boolean", "default": False, "description": "Explicitly accept LICENSE-MINIMAX-H3.txt terms"},
                                        "territory": {"type": "string", "description": "Optional ISO country/region code for territorial eligibility check"},
                                        "require_model_license": {"type": "boolean", "default": False},
                                    },
                                }
                            }
                        },
                    },
                    "responses": {"201": {"description": "Created JobRecord"}},
                },
            },
            "/v1/jobs/{id}": {
                "get": {
                    "operationId": "getJob",
                    "summary": "Get a job by ID",
                    "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "JobRecord"}, "404": {"description": "Not found"}},
                }
            },
            "/v1/jobs/{id}/cancel": {
                "post": {
                    "operationId": "cancelJob",
                    "summary": "Cancel a job by ID",
                    "parameters": [{"name": "id", "in": "path", "required": True, "schema": {"type": "string"}}],
                    "responses": {"200": {"description": "Cancelled JobRecord"}, "404": {"description": "Not found"}},
                }
            },
        },
    }


def make_handler(engine: StudioEngine, token: str | None, server_url: str):
    class GatewayHandler(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return  # Keep stdout/stderr clean during tests & MCP runs

        def _cors_headers(self) -> dict[str, str]:
            origin = self.headers.get("Origin", "")
            if origin in ALLOWED_ORIGINS:
                return {
                    "Access-Control-Allow-Origin": origin,
                    "Access-Control-Allow-Headers": "Authorization, Content-Type",
                    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
                    "Vary": "Origin",
                }
            return {}

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in self._cors_headers().items():
                self.send_header(k, v)
            self.end_headers()
            self.wfile.write(body)

        def _check_auth(self) -> bool:
            if not token:
                return True
            auth = self.headers.get("Authorization", "")
            if not auth.startswith("Bearer "):
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized", "message": "Missing Bearer token."})
                return False
            supplied = auth[7:].strip()
            if not hmac.compare_digest(supplied, token):
                self._send_json(HTTPStatus.UNAUTHORIZED, {"error": "unauthorized", "message": "Invalid Bearer token."})
                return False
            return True

        def _read_json_body(self) -> dict[str, Any] | None:
            raw_len = self.headers.get("Content-Length", "0")
            try:
                length = int(raw_len)
            except ValueError:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_content_length"})
                return None
            if length > MAX_BODY_BYTES:
                self.close_connection = True
                self._send_json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "payload_too_large", "max_bytes": MAX_BODY_BYTES})
                return None
            if length <= 0:
                return {}
            data = self.rfile.read(length)
            try:
                parsed = json.loads(data.decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "invalid_json"})
                return None
            if not isinstance(parsed, dict):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "json_object_required"})
                return None
            return parsed

        def do_OPTIONS(self) -> None:  # noqa: N802
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Content-Length", "0")
            for k, v in self._cors_headers().items():
                self.send_header(k, v)
            self.end_headers()

        def _send_html(self, code: int, html: str) -> None:
            body = html.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("X-Frame-Options", "DENY")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            if path in ("/", "/index.html"):
                self._send_html(HTTPStatus.OK, render_dashboard_html())
                return
            if path in ("/assets/sps-studio-icon.jpg", "/assets/sps-hero-banner.jpg"):
                asset_file = Path(__file__).resolve().parent.parent / "docs" / path.lstrip("/")
                if asset_file.is_file():
                    data = asset_file.read_bytes()
                    self.send_response(HTTPStatus.OK)
                    self.send_header("Content-Type", "image/jpeg")
                    self.send_header("Content-Length", str(len(data)))
                    self.send_header("X-Content-Type-Options", "nosniff")
                    self.end_headers()
                    self.wfile.write(data)
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "asset_not_found"})
                return
            if path == "/health":
                self._send_json(HTTPStatus.OK, {"ok": True, "brand": __brand__, "version": __version__})
                return
            if path == "/openapi.json":
                self._send_json(HTTPStatus.OK, build_openapi_spec(server_url))
                return
            if not self._check_auth():
                return
            if path == "/v1/status":
                self._send_json(HTTPStatus.OK, engine.status())
                return
            if path == "/v1/jobs":
                qs = parse_qs(parsed.query)
                status = qs.get("status", [None])[0]
                self._send_json(HTTPStatus.OK, {"jobs": engine.list_jobs(status=status)})
                return
            if path.startswith("/v1/jobs/"):
                job_id = path.split("/", 3)[3]
                job = engine.get_job(job_id)
                if job is None:
                    self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found", "id": job_id})
                else:
                    self._send_json(HTTPStatus.OK, job.to_dict())
                return
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "route_not_found", "path": path})

        def do_POST(self) -> None:  # noqa: N802
            parsed = urlparse(self.path)
            path = parsed.path
            if not self._check_auth():
                return
            body = self._read_json_body()
            if body is None:
                return
            try:
                if path == "/v1/gate":
                    self._send_json(HTTPStatus.OK, build_gate_decision(**body).to_dict())
                    return
                if path == "/v1/plan":
                    self._send_json(
                        HTTPStatus.OK,
                        plan_execution(
                            vram_gib=float(body.get("vram_gib", 16.0)),
                            ram_gib=float(body.get("ram_gib", 24.0)),
                            backend=str(body.get("backend", "cuda")),
                            aspect=str(body.get("aspect", "16:9")),
                            seconds=float(body.get("seconds", 10.0)),
                            quality=str(body.get("quality", "light")),
                            apple_silicon_gen=int(body.get("apple_silicon_gen", 5)),
                        ).to_dict(),
                    )
                    return
                if path == "/v1/compile-prompt":
                    self._send_json(HTTPStatus.OK, compile_h3_prompt(**body).to_dict())
                    return
                if path == "/v1/lint-prompt":
                    self._send_json(HTTPStatus.OK, lint_h3_prompt(str(body.get("prompt", ""))).to_dict())
                    return
                if path == "/v1/jobs":
                    rec = engine.submit_job(**body)
                    self._send_json(HTTPStatus.CREATED, rec.to_dict())
                    return
                if path.startswith("/v1/jobs/") and path.endswith("/cancel"):
                    job_id = path[len("/v1/jobs/") : -len("/cancel")]
                    rec = engine.cancel_job(job_id)
                    self._send_json(HTTPStatus.OK, rec.to_dict())
                    return
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "route_not_found", "path": path})
            except ComplianceError as exc:
                self._send_json(HTTPStatus.UNAVAILABLE_FOR_LEGAL_REASONS, exc.to_dict())
            except KeyError as exc:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "not_found", "message": str(exc)})
            except (TypeError, ValueError) as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "validation_error", "message": str(exc)})

    return GatewayHandler


def create_server(
    *,
    host: str = "127.0.0.1",
    port: int = 8787,
    engine: StudioEngine | None = None,
    token: str | None = None,
    require_auth: bool = True,
) -> tuple[ThreadingHTTPServer, str | None]:
    """Create a ThreadingHTTPServer bound to host:port."""
    eng = engine or StudioEngine()
    tok = (token or secrets.token_urlsafe(24)) if require_auth else None
    server_url = f"http://{host}:{port}"
    handler = make_handler(eng, tok, server_url)
    httpd = ThreadingHTTPServer((host, port), handler)
    return httpd, tok
