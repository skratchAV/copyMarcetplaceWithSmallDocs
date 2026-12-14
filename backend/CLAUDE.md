# Backend (FastAPI)

Бэк маркетплейса объявлений (копия 999.md): HTTP API для фронта (`../frontend`) — хранит данные в PostgreSQL и реализует бизнес-логику площадки. Фронт входит по токену (`Authorization: Bearer`), язык ответов (ro/ru) выбирается по `Accept-Language`. Формат ответов (`{data: …}`, ошибки проверки 422 `{message, errors}`) совпадает с прежним Laravel-бэком, на него рассчитан фронт.

Запуск, команды и общие правила — в `../CLAUDE.md`. Python и uv только в Docker (`docker compose exec backend ...`), локально не ставим.
