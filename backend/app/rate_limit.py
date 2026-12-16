import math
import time
from collections import deque

from fastapi import HTTPException, Request, status

from app.auth import CurrentUser


class AttemptLimiter:
    """Счётчик попыток в скользящем окне; живёт в памяти процесса, поэтому рассчитан на один воркер."""

    def __init__(self, max_attempts: int, window_seconds: float) -> None:
        self.max_attempts = max_attempts
        self.window_seconds = window_seconds
        self._attempts: dict[str, deque[float]] = {}

    def seconds_until_allowed(self, key: str) -> float | None:
        """Засчитывает попытку; если лимит исчерпан, возвращает время ожидания."""
        now = time.monotonic()
        attempts = self._attempts.setdefault(key, deque())
        while attempts and attempts[0] <= now - self.window_seconds:
            attempts.popleft()
        if len(attempts) >= self.max_attempts:
            return attempts[0] + self.window_seconds - now
        attempts.append(now)
        return None

    def reset(self) -> None:
        self._attempts.clear()


# Защищает вход и регистрацию от перебора паролей.
auth_attempts = AttemptLimiter(max_attempts=6, window_seconds=60)
# Не даёт заспамить продавцов сообщениями.
message_attempts = AttemptLimiter(max_attempts=30, window_seconds=60)


def _reject_if_limited(limiter: AttemptLimiter, key: str) -> None:
    wait_seconds = limiter.seconds_until_allowed(key)
    if wait_seconds is not None:
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too Many Attempts.",
            headers={"Retry-After": str(math.ceil(wait_seconds))},
        )


async def limit_auth_attempts(request: Request) -> None:
    _reject_if_limited(auth_attempts, request.client.host if request.client else "unknown")


async def limit_message_attempts(user: CurrentUser) -> None:
    _reject_if_limited(message_attempts, str(user.id))
