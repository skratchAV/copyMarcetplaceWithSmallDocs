# Marketplace (копия 999.md)

Проект маркетплейса объявлений, копия реального сайта [999.md](https://999.md).

Монорепозиторий из двух проектов:

| Проект | Папка | Стек |
|---|---|---|
| Бэк | `backend/` | Python 3.13 + FastAPI, SQLAlchemy 2 (async) + Alembic, PostgreSQL 17 |
| Фронт | `frontend/` | Next.js 16 (App Router), TypeScript, PWA, CSS Modules |

## Структура

```
.
├── backend/              # FastAPI API
├── frontend/             # Next.js приложение
│   ├── src/app/          # роуты App Router, manifest.ts (PWA-манифест)
│   ├── src/components/   # общие компоненты (ServiceWorkerRegister и т.д.)
│   ├── public/           # статика, sw.js (service worker), PWA-иконки
│   └── Dockerfile        # прод-образ фронта (Next.js standalone)
├── docker/python/        # dev-образ бэка: зависимости внутри образа, код монтируется из backend/
├── docker/postgres/      # init-скрипт: создаёт тестовую базу <DB_DATABASE>_test
├── docker-compose.yml    # сервисы backend (порт 8000) и postgres (порт 5432)
└── .env.example          # переменные для docker-compose
```

## Фронт (`frontend/`)

- **Next.js 16 отличается от того, что ты знаешь.** Перед написанием кода читай `frontend/AGENTS.md` и нужный гайд в `frontend/node_modules/next/dist/docs/`.
- Стили только через **CSS Modules** (`*.module.css`). Tailwind и CSS-in-JS не используем. Глобальные стили только в `src/app/globals.css`.
- Импорт-алиас: `@/*` → `src/*`.
- PWA: манифест в `src/app/manifest.ts` (отдаётся как `/manifest.webmanifest`), service worker в `public/sw.js`, регистрация в `src/components/ServiceWorkerRegister.tsx` (подключён в `layout.tsx`), заголовки для `/sw.js` в `next.config.ts`. Иконки `public/icon-192x192.png` и `public/icon-512x512.png` пока заглушки.
- В `next.config.ts` включены `cacheComponents`, `partialPrefetching` и `output: "standalone"` (нужен для Docker-образа).
- Для разработки фронт запускается локально через npm, не в Docker.
- Данные берутся из API бэка только в серверных компонентах (`src/lib/api`); адрес — `NEXT_PUBLIC_API_URL`, по умолчанию `http://localhost:8000`.
- Вход хранится в httpOnly-cookie: запросы с токеном идут только из серверных компонентов и серверных действий, в браузер токен не попадает.

Команды (из `frontend/`):

```bash
npm install
npm run dev      # dev-сервер, http://localhost:3000
npm run build    # прод-сборка + проверка типов
npm start        # запуск прод-сборки
npm run lint     # ESLint
```

Запуск фронта на другом устройстве через Docker (из корня репозитория):

```bash
docker build -t marketplace-frontend ./frontend
# адрес API встраивается в бандл при сборке:
# docker build --build-arg NEXT_PUBLIC_API_URL=http://<host>:8000 -t marketplace-frontend ./frontend
docker run -d -p 3000:3000 --name marketplace-frontend marketplace-frontend   # http://<host>:3000
# по обычному HTTP (без TLS) cookie входа с флагом Secure браузер отбрасывает: добавьте -e SESSION_COOKIE_SECURE=false
```

## Бэк (`backend/`)

- Python и uv локально **не установлены**: бэк и PostgreSQL запускаются только через Docker.
- Зависимости (`backend/pyproject.toml` + `uv.lock`) ставятся в образ (`/opt/venv`), а не в смонтированную папку: чтение библиотек через Docker-монтирование диска Windows очень медленное. После изменения зависимостей образ пересобирается.
- Адрес БД передаёт `docker-compose.yml` в `DATABASE_URL`; uvicorn перезапускается сам при правках в `backend/app/`.
- Тесты (pytest) идут на настоящем PostgreSQL, в отдельной базе `<DB_DATABASE>_test`, а не в базе разработки.
- Подробности по бэку: `backend/CLAUDE.md`.

Команды (из корня репозитория):

```bash
cp .env.example .env                                     # один раз, при необходимости поправить
docker compose up -d --build                             # backend на http://localhost:8000 + postgres
docker compose exec backend alembic upgrade head         # миграции
docker compose exec backend alembic revision --autogenerate -m "<что меняется>"  # новая миграция по моделям
docker compose exec backend python -m app.seed           # справочники и демо-объявления
docker compose exec backend pytest                       # тесты
docker compose exec backend uv add <pkg>                 # зависимость (затем docker compose up -d --build)
docker compose down                                      # остановить
```

Документация API (Swagger): http://localhost:8000/docs.

## Соглашения

- Секреты в git не коммитим: `.env` игнорируется, в репозитории только `.env.example`.
- Фронт и бэк общаются по HTTP API (бэк на порту 8000).
- Разработка ведётся локально, в отдельной ветке от `main`, а не в worktree: контейнер бэка монтирует `backend/` этой папки. В `main` напрямую не коммитим.
- Коммит, пуш и merge request — только после явного одобрения владельца проекта. До одобрения изменения остаются незакоммиченными в ветке.

## Документация

- Собственные `CLAUDE.md` проектов (`backend/`, `frontend/` и т.д.) — короткие: только назначение проекта и его функционала. Без пересказа кода, структуры файлов и деталей реализации.
- Код самодокументируемый: из названий модулей, классов, функций и переменных при чтении должно быть понятно, какую проблему решает код или какой функционал реализует. Комментарии — только там, где «почему» нельзя выразить кодом.
