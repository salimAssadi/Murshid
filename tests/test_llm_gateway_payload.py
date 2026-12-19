"""Gateway model ids are forwarded to OpenAI-compatible servers as-is."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.core.llm_runtime import LlmRuntimeConfig, normalize_litellm_model
from app.services.llm_client import LLMClient


class _CaptureHandler(BaseHTTPRequestHandler):
    captured: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        self.captured.append(payload)
        body = {
            "id": "chatcmpl-test",
            "object": "chat.completion",
            "created": 0,
            "model": payload.get("model"),
            "choices": [
                {
                    "index": 0,
                    "message": {"role": "assistant", "content": "pong"},
                    "finish_reason": "stop",
                }
            ],
            "usage": {
                "prompt_tokens": 1,
                "completion_tokens": 1,
                "total_tokens": 2,
            },
        }
        raw = json.dumps(body).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def log_message(self, format: str, *args: object) -> None:  # noqa: A003
        return


def test_normalize_keeps_gateway_id_for_litellm_routing() -> None:
    assert (
        normalize_litellm_model(
            "ag/gemini-2.5-flash-lite",
            "http://127.0.0.1:20128/v1",
        )
        == "openai/ag/gemini-2.5-flash-lite"
    )


def test_compatible_gateway_receives_raw_ag_model_id() -> None:
    _CaptureHandler.captured = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _CaptureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        host, port = server.server_address[:2]
        client = LLMClient(
            LlmRuntimeConfig(
                llm_model="ag/gemini-2.5-flash-lite",
                embedding_model="ag/gemini-embedding-001",
                embedding_dimensions=1536,
                rag_top_k=5,
                mock_mode=False,
                source="workspace",
                api_base=f"http://{host}:{port}/v1",
                api_key="sk-local-dummy",
            )
        )
        result = client.complete(
            messages=[{"role": "user", "content": "ping"}],
        )
        assert result["content"] == "pong"
        assert _CaptureHandler.captured, "gateway received no chat request"
        assert _CaptureHandler.captured[0]["model"] == "ag/gemini-2.5-flash-lite"
    finally:
        server.shutdown()
        server.server_close()
