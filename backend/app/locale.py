"""Сайт двуязычный (ro/ru): язык ответа API выбирается по заголовку Accept-Language."""

from contextvars import ContextVar
from typing import Any

from starlette.datastructures import Headers
from starlette.types import ASGIApp, Receive, Scope, Send

SUPPORTED_LOCALES = ("ro", "ru")
FALLBACK_LOCALE = "ro"

_current_locale: ContextVar[str] = ContextVar("current_locale", default=FALLBACK_LOCALE)


def current_locale() -> str:
    return _current_locale.get()


def preferred_locale(accept_language: str | None) -> str:
    """Сначала точное совпадение языка, затем по основному коду («ru-RU» → «ru»), иначе румынский."""
    requested = _languages_by_preference(accept_language or "")
    for language in requested:
        if language in SUPPORTED_LOCALES:
            return language
    for language in requested:
        primary = language.split("-")[0]
        if primary in SUPPORTED_LOCALES:
            return primary
    return FALLBACK_LOCALE


def _languages_by_preference(accept_language: str) -> list[str]:
    weighted: list[tuple[float, int, str]] = []
    for order, part in enumerate(accept_language.split(",")):
        language, _, params = part.strip().partition(";")
        if not language:
            continue
        quality = 1.0
        if params.strip().startswith("q="):
            try:
                quality = float(params.strip()[2:])
            except ValueError:
                quality = 0.0
        weighted.append((-quality, order, language.strip().lower().replace("_", "-")))
    return [language for _, _, language in sorted(weighted)]


def translated(record: Any, field: str) -> str | None:
    return getattr(record, f"{field}_{current_locale()}", None) or getattr(record, f"{field}_{FALLBACK_LOCALE}")


class AcceptLanguageMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        token = _current_locale.set(preferred_locale(Headers(scope=scope).get("accept-language")))
        try:
            await self.app(scope, receive, send)
        finally:
            _current_locale.reset(token)
