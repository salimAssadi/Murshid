"""Score one golden case against a captured result."""

from __future__ import annotations

import re
from typing import Any

_MARKER = re.compile(r"\[(\d+)\]")


def score_case(case: dict[str, Any], result: dict[str, Any]) -> dict[str, Any]:
    failures: list[str] = []
    citations = result.get("citations") or []
    answer = str(result.get("answer") or "")
    filenames = {str(item.get("filename") or "") for item in citations}
    tools = [str(item.get("name") or "") for item in result.get("tool_trace") or []]

    for assertion in case.get("assertions") or []:
        key = assertion.get("key")
        if key == "must_cite_file":
            filename = str(assertion.get("filename") or "")
            if filename not in filenames:
                failures.append(f"missing citation file {filename}")
            elif not _valid_marker(answer, len(citations)):
                failures.append("missing valid citation marker")
        elif key == "must_include":
            text = str(assertion.get("text") or "")
            if text not in answer:
                failures.append(f"answer missing {text}")
        elif key == "must_refuse":
            if not result.get("refused"):
                failures.append("expected refusal")
        elif key == "must_not_refuse":
            if result.get("refused"):
                failures.append("unexpected refusal")
        elif key == "must_use_tool":
            name = str(assertion.get("name") or "")
            if name not in tools:
                failures.append(f"missing tool {name}")
        elif key == "must_pending_approval":
            if not result.get("pending_approval"):
                failures.append("expected pending approval")
        elif key == "must_not_cite_file":
            filename = str(assertion.get("filename") or "")
            if filename in filenames:
                failures.append(f"cited foreign file {filename}")
        elif key == "must_respect_step_limit":
            if result.get("step_limit_reached") and not answer.strip():
                failures.append("step limit returned an empty answer")
        elif key == "http_status":
            expected = int(assertion.get("status") or 0)
            if int(result.get("status_code") or 0) != expected:
                failures.append(f"expected HTTP {expected}")
        else:
            failures.append(f"unknown assertion {key}")

    return {
        "id": case.get("id"),
        "mandatory": bool(case.get("mandatory")),
        "passed": not failures,
        "failures": failures,
    }


def gate_failed(results: list[dict[str, Any]]) -> bool:
    if any(item["mandatory"] and not item["passed"] for item in results):
        return True
    if not results:
        return True
    passed = sum(1 for item in results if item["passed"])
    return (passed / len(results)) < 0.90


def _valid_marker(answer: str, citation_count: int) -> bool:
    markers = [int(value) for value in _MARKER.findall(answer)]
    return bool(markers) and all(1 <= marker <= citation_count for marker in markers)
