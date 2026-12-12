"""Streaming, tool-dispatch, and provider-error demonstrations."""

from __future__ import annotations

import argparse
import asyncio
import json
from collections.abc import AsyncIterator, Callable
from typing import Any

from provider import ProviderRequestError, classify_provider_error


class StreamInterrupted(Exception):
    pass


async def mock_stream(text: str, *, interrupted: bool = False) -> AsyncIterator[str]:
    chunks = ["MOCK chunk 1: ", "chunk 2: ", f"{text}"]
    for index, chunk in enumerate(chunks):
        await asyncio.sleep(0)
        yield chunk
        if interrupted and index == 0:
            raise StreamInterrupted("simulated stream interruption")


async def collect_stream(text: str, *, interrupted: bool = False) -> dict[str, Any]:
    chunks: list[str] = []
    try:
        async for chunk in mock_stream(text, interrupted=interrupted):
            chunks.append(chunk)
        return {"ok": True, "text": "".join(chunks), "chunks": len(chunks)}
    except StreamInterrupted as error:
        return {
            "ok": False,
            "text": "".join(chunks),
            "chunks": len(chunks),
            "error": str(error),
        }


def dispatch_tool(call: dict[str, Any]) -> dict[str, Any]:
    tools: dict[str, Callable[[dict[str, Any]], dict[str, Any]]] = {
        "lookup_notice": lambda arguments: {
            "notice": f"No live lookup in mock mode for {arguments.get('topic', 'unknown')}"
        }
    }
    name = call.get("name")
    if name not in tools:
        raise ValueError(f"unknown tool: {name}")
    arguments = call.get("arguments", {})
    if not isinstance(arguments, dict):
        raise ValueError("tool arguments must be an object")
    return tools[name](arguments)


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--interrupt", action="store_true")
    args = parser.parse_args()

    result = await collect_stream("stream complete", interrupted=args.interrupt)
    print(json.dumps({"stream": result}, indent=2))
    print(json.dumps({"tool": dispatch_tool({"name": "lookup_notice", "arguments": {"topic": "exams"}})}, indent=2))
    print(json.dumps({"401": classify_provider_error(401), "429": classify_provider_error(429), "503": classify_provider_error(503)}, indent=2))


if __name__ == "__main__":
    asyncio.run(main())
