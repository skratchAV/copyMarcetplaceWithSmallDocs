"""
Разбор входных данных так же, как их понимал фронт при Laravel:
- строки обрезаются по краям, пустые считаются отсутствующими;
- параметры вида filters[slug][min]=… собираются во вложенные словари;
- строки не в UTF-8 отклоняются ответом 400: PostgreSQL отверг бы их ошибкой запроса.
"""

import json
import re
from typing import Any
from urllib.parse import parse_qsl

from fastapi import HTTPException, Request, status
from starlette.types import ASGIApp, Receive, Scope, Send

UNTRIMMED_FIELDS = frozenset({"password", "password_confirmation"})
MALFORMED_UTF8 = "Request contains malformed UTF-8."
_BRACKETED_KEY = re.compile(r"^([^\[]+)((?:\[[^\]]*\])+)$")


def normalize_input(value: Any, field: str | None = None) -> Any:
    if isinstance(value, dict):
        return {key: normalize_input(item, key) for key, item in value.items()}
    if isinstance(value, list):
        return [normalize_input(item) for item in value]
    if isinstance(value, str):
        cleaned = value if field in UNTRIMMED_FIELDS else value.strip()
        return cleaned or None
    return value


async def read_json_object(request: Request) -> dict[str, Any]:
    body = await request.body()
    if not body.strip():
        return {}
    try:
        data = json.loads(body)
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, MALFORMED_UTF8) from None
    except json.JSONDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Request body is not valid JSON.") from None
    if not isinstance(data, dict):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Request body must be a JSON object.")
    return normalize_input(data)


def decode_query_pairs(query_string: bytes) -> list[tuple[str, str]]:
    try:
        return parse_qsl(query_string.decode("latin-1"), keep_blank_values=True, encoding="utf-8", errors="strict")
    except UnicodeDecodeError:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, MALFORMED_UTF8) from None


def read_query(request: Request) -> dict[str, Any]:
    nested: dict[str, Any] = {}
    for key, value in decode_query_pairs(request.scope["query_string"]):
        _place(nested, _key_path(key), value)
    return normalize_input(nested)


def _key_path(key: str) -> list[str]:
    match = _BRACKETED_KEY.match(key)
    if match is None:
        return [key]
    return [match.group(1), *re.findall(r"\[([^\]]*)\]", match.group(2))]


def _place(target: dict[str, Any], path: list[str], value: str) -> None:
    *parents, last = path
    for key in parents:
        key = key or str(len(target))
        child = target.get(key)
        if not isinstance(child, dict):
            child = target[key] = {}
        target = child
    target[last or str(len(target))] = value


class RejectMalformedUtf8QueryMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http":
            try:
                decode_query_pairs(scope["query_string"])
            except HTTPException as error:
                await _send_bad_request(send, error.detail)
                return
        await self.app(scope, receive, send)


async def _send_bad_request(send: Send, message: str) -> None:
    body = json.dumps({"message": message}).encode()
    await send({
        "type": "http.response.start",
        "status": status.HTTP_400_BAD_REQUEST,
        "headers": [(b"content-type", b"application/json"), (b"content-length", str(len(body)).encode())],
    })
    await send({"type": "http.response.body", "body": body})
