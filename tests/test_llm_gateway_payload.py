"""Gateway model ids are forwarded to OpenAI-compatible servers as-is."""

from __future__ import annotations

import json
import threading
from dataclasses import replace
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from app.services.llm.registry import LlmRuntimeConfig, openai_sdk_model_id
from app.services.llm.service import LLMClient


class _CaptureHandler(BaseHTTPRequestHandler):
    captured: list[dict] = []

    def do_POST(self) -> None:  # noqa: N802
        length = int(self.headers.get("Content-Length", "0"))
        payload = json.loads(self.rfile.read(length).decode("utf-8"))
        self.captured.append({"path": self.path, "payload": payload})
        if self.path.endswith("/embeddings"):
            body = {
                "object": "list",
                "data": [
                    {
                        "object": "embedding",
                        "index": 0,
                        "embedding": [0.0] * 1536,
                    }
                ],
                "model": payload.get("model"),
                "usage": {"prompt_tokens": 1, "total_tokens": 1},
            }
        else:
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


def test_openai_sdk_strips_official_prefix_and_keeps_gateway_id() -> None:
    assert openai_sdk_model_id("openai/gpt-4o-mini") == "gpt-4o-mini"
    assert openai_sdk_model_id("ag/gemini-2.5-flash-lite") == "ag/gemini-2.5-flash-lite"
    assert (
        openai_sdk_model_id("openai/ag/gemini-2.5-flash-lite")
        == "ag/gemini-2.5-flash-lite"
    )


def _client_for(server: ThreadingHTTPServer, **overrides: object) -> LLMClient:
    host, port = server.server_address[:2]
    config = LlmRuntimeConfig(
        llm_model="ag/gemini-2.5-flash-lite",
        embedding_model="ag/gemini-embedding-001",
        embedding_dimensions=1536,
        rag_top_k=5,
        mock_mode=False,
        source="workspace",
        api_base=f"http://{host}:{port}/v1",
        api_key="sk-local-dummy",
    )
    if overrides:
        config = replace(config, **overrides)
    return LLMClient(config)


def test_compatible_gateway_receives_raw_ag_model_id() -> None:
    _CaptureHandler.captured = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _CaptureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        client = _client_for(server)
        result = client.complete(
            messages=[{"role": "user", "content": "ping"}],
        )
        assert result["content"] == "pong"
        chat_calls = [
            item for item in _CaptureHandler.captured if item["path"].endswith("/chat/completions")
        ]
        assert chat_calls, "gateway received no chat request"
        assert chat_calls[0]["payload"]["model"] == "ag/gemini-2.5-flash-lite"
    finally:
        server.shutdown()
        server.server_close()


def test_gateway_embedding_sends_dimensions_for_gemini_only() -> None:
    _CaptureHandler.captured = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), _CaptureHandler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        gemini_client = _client_for(server)
        gemini_client.embed_texts(["hello"])
        embed_calls = [
            item for item in _CaptureHandler.captured if item["path"].endswith("/embeddings")
        ]
        assert embed_calls, "gateway received no embedding request"
        assert embed_calls[0]["payload"]["model"] == "ag/gemini-embedding-001"
        assert embed_calls[0]["payload"]["dimensions"] == 1536

        _CaptureHandler.captured = []
        openai_client = _client_for(
            server,
            embedding_model="openai/text-embedding-3-small",
        )
        openai_client.embed_texts(["hello"])
        openai_calls = [
            item for item in _CaptureHandler.captured if item["path"].endswith("/embeddings")
        ]
        assert openai_calls, "gateway received no OpenAI embedding request"
        assert openai_calls[0]["payload"]["model"] == "text-embedding-3-small"
        assert "dimensions" not in openai_calls[0]["payload"]
    finally:
        server.shutdown()
        server.server_close()
