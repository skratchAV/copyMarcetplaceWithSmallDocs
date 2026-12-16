# Чат с продавцом и избранное с персональной выдачей — план реализации

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Вход на фронте, чат покупателя с продавцом и избранное, которое незаметно меняет порядок выдачи каталога по рубрике и цене.

**Architecture:** Бэк (FastAPI) получает API избранного и переписки поверх уже существующих таблиц `favorites`, `conversations`, `messages`; персональный порядок — выражение `ORDER BY` в запросе каталога, профиль считается подзапросами из избранного. Фронт (Next.js 16) хранит токен в httpOnly-cookie, всё общение с бэком — в серверных компонентах и серверных действиях; чат обновляется опросом.

**Tech Stack:** Python 3.13, FastAPI, SQLAlchemy 2 async, Alembic, PostgreSQL 17, pytest; Next.js 16 App Router, React 19, TypeScript, CSS Modules.

**Spec:** `docs/superpowers/specs/2026-12-16-chat-and-personalized-favorites-design.md` — читать вместе с планом.

## Global Constraints

- Бэк: ответы `{data: …}`, списки — `paginate` + `paginated_payload` (`app/pagination.py`), ошибки проверки — 422 `{message, errors}` через `ErrorBag` / `InvalidInput` (`app/errors.py`).
- Python только в Docker: тесты `docker compose exec backend pytest <путь> -v`, миграции `docker compose exec backend alembic revision --autogenerate -m "<что>"`, затем `alembic upgrade head`.
- Фронт: только CSS Modules; данные с бэка только в серверных компонентах и серверных действиях (`src/lib/api`, `src/lib/actions`); импорт-алиас `@/*`.
- Next 16 отличается от известного: перед кодом фронта прочитать `frontend/AGENTS.md`, `node_modules/next/dist/docs/app/guides/authentication-with-cache-components.md`, `…/guides/forms.md` и нужные гайды рядом. Включён `cacheComponents`: всё, что читает `cookies()`, — внутри `<Suspense>`.
- Публичные запросы (рубрики, места) cookie не читают, чтобы оставаться кэшируемыми.
- Чужой диалог — 404. Сообщение — текст 1–2000 символов после обрезки пробелов.
- Персонализация: только когда пользователь вошёл и `sort` не передан; профиль по паре «листовая рубрика + тип предложения»; `closeness` = 1 внутри `[min/1.2, max×1.2]`, иначе `max(0, 1 − |ln(price/граница)|/ln 2)`; бренд +0.3; порядок `round(relevance, 1) DESC, published_at DESC, id DESC`.
- Код самодокументируемый, комментарии только про «почему»; `CLAUDE.md` проектов — коротко, без пересказа кода.

## Review Focus

1. **Явный выбор «Новые»** у пользователя с избранным → обычный порядок «новые сверху», не персональный (тест в Task 6, проверка списка в Task 7).
2. **Постраничный вывод с персонализацией** → страницы 1 и 2 не пересекаются и вместе дают всю выдачу (тест в Task 6).
3. **`?next=//evil.example` или `?next=https://…` на входе** → после входа переход на `/`, а не на чужой сайт (проверка в Task 1).
4. **Устаревшая cookie (токен удалён на бэке)** → сайт показывает гостя, страницы не падают, «Сообщения» редиректят на вход (проверка в Task 1).
5. **Объявление сняли, пока диалог открыт** → отправка отклоняется 422, интерфейс показывает «Объявление больше не активно», а не ошибку страницы (тест в Task 2, проверка в Task 3).

---

### Task 1: Вход, регистрация и выход на фронте

**Files:**
- Modify: `frontend/src/lib/api/client.ts`, `frontend/src/lib/api/types.ts`, `frontend/src/components/SiteHeader.tsx` (+ `.module.css`)
- Create: `frontend/src/lib/session.ts`, `frontend/src/lib/safeNextPath.ts`, `frontend/src/lib/actions/auth.ts`, `frontend/src/app/login/page.tsx`, `frontend/src/app/register/page.tsx`, `frontend/src/components/auth/LoginForm.tsx`, `frontend/src/components/auth/RegisterForm.tsx` (+ общий `AuthForm.module.css`), `frontend/src/components/HeaderAccount.tsx`

**Interfaces:**
- Consumes: бэк `POST /api/auth/login {login, password}`, `POST /api/auth/register {name, email, phone, password, password_confirmation}` → `{token, user}`, `POST /api/auth/logout`, `GET /api/me`.
- Produces:
  - `client.ts`: `requestApi<T>(path: string, options?: { method?: "GET" | "POST" | "PUT" | "DELETE"; query?: URLSearchParams; body?: unknown; token?: string | null }): Promise<T>` — при 204 возвращает `undefined as T`; `fetchFromApi(path, query?)` остаётся и делегирует ему. `ApiError` получает геттер `isUnauthenticated` (401).
  - `types.ts`: `CurrentUser = { id: number; name: string; email: string; phone: string; locale: string; role: string; member_since: string | null; unread_messages_count: number }` (`unread_messages_count` появится на бэке в Task 2; до тех пор `undefined` — показывать счётчик только если `> 0`). `FormState = { errors: Record<string, string[]>; values?: Record<string, string> }`.
  - `session.ts` (`import "server-only"`): `SESSION_COOKIE = "session_token"`; `getSessionToken(): Promise<string | null>`; `saveSessionToken(token: string): Promise<void>` (httpOnly, `sameSite: "lax"`, `secure` при `NODE_ENV === "production"`, `path: "/"`, `maxAge` 30 дней); `clearSessionToken(): Promise<void>`; `getViewer = cache(async (): Promise<CurrentUser | null>)` — `/me` с токеном, 401 → `null`; `requireViewer(nextPath: string): Promise<{ viewer: CurrentUser; token: string }>` — без входа `redirect("/login?next=" + encodeURIComponent(nextPath))`.
  - `safeNextPath(raw: string | null | undefined): string` — возвращает `raw`, только если он начинается с `/`, а второй символ не `/` и не `\`; иначе `"/"`.
  - `actions/auth.ts` (`"use server"`): `login(prev: FormState, formData: FormData): Promise<FormState>`, `register(prev: FormState, formData: FormData): Promise<FormState>` — при 422 возвращают `errors` бэка и введённые значения (без паролей), при успехе `saveSessionToken` и `redirect(safeNextPath(formData.get("next")))`; `logout(): Promise<void>` — вызывает `/auth/logout`, ошибку бэка игнорирует, всегда `clearSessionToken()` и `redirect("/")`.

- [ ] **Step 1: Прочитать гайды Next** (`authentication-with-cache-components.md`, `forms.md`, раздел про `cookies()` в `node_modules/next/dist/docs/app/api-reference`), записать в заметки задачи, как в этой версии ставятся cookie из серверного действия и как `useActionState` принимает действие.
- [ ] **Step 2: Реализовать `requestApi`, `safeNextPath`, `session.ts`, `actions/auth.ts`** по интерфейсам выше.
- [ ] **Step 3: Страницы `/login` и `/register`.** Поля: вход — «Email или телефон» (`login`), «Пароль»; регистрация — «Имя», «Email», «Телефон» (подсказка `+373XXXXXXXX`), «Пароль», «Повторите пароль». Скрытое поле `next` из `searchParams.next`. Ошибки — под полями (ключи как у бэка: `login`, `email`, `phone`, `password`, `name`); 429 — общая ошибка «Слишком много попыток, попробуйте через минуту». Ссылки «Нет аккаунта? Зарегистрироваться» / «Уже есть аккаунт? Войти» сохраняют `next`. Вошедшего пользователя страницы редиректят на `safeNextPath(next)`.
- [ ] **Step 4: Шапка.** `SiteHeader` рендерит `<Suspense fallback={null}><HeaderAccount /></Suspense>`. `HeaderAccount`: гость — ссылка «Войти» (`/login`); вошедший — «Избранное» (`/favorites`), «Сообщения» (`/messages`) с бейджем `unread_messages_count`, если `> 0`, имя и кнопка «Выйти» (форма с действием `logout`).
- [ ] **Step 5: Проверить сборку.** Run: `cd frontend && npm run build && npm run lint` — Expected: без ошибок.
- [ ] **Step 6: Проверить в браузере** (`npm run dev`, бэк поднят и засижен; тестовый пользователь из `backend/app/seed/demo_listings.py`): регистрация нового пользователя с неверным телефоном — ошибка у поля; вход тестовым пользователем — в шапке имя; `httpOnly` у cookie (`document.cookie` её не содержит); выход — снова «Войти»; `/login?next=//evil.example` и `/login?next=https://evil.example` после входа ведут на `/` (Review Focus 3); удалить токен в базе (`docker compose exec postgres psql … -c "delete from access_tokens"`) и обновить страницу — шапка показывает «Войти», ошибок нет (Review Focus 4).
- [ ] **Step 7: Commit**

```bash
git add frontend/src
git commit -m "фронт: вход, регистрация и выход через httpOnly-cookie"
```

---

### Task 2: API переписки на бэке

**Files:**
- Create: `backend/app/messaging/__init__.py`, `backend/app/messaging/conversations.py`, `backend/app/api/conversations.py`, `backend/tests/test_conversations_api.py`
- Modify: `backend/app/api/__init__.py`, `backend/app/api/accounts.py` (`/me`), `backend/app/presenters.py`, `backend/app/rate_limit.py`, `backend/tests/conftest.py`

**Interfaces:**
- Consumes: модели `Conversation`, `Message`, `Listing` (`is_visible_in_catalog`, `not_deleted`), `CurrentUser`, фабрики `make_listing`, `make_user`, `make_token`, `make_conversation`, `make_message`.
- Produces (все пути под `/api`, только для вошедших):
  - `POST /listings/{listing_id}/messages {body}` → 201 `{"data": ConversationSummary}`; создаёт диалог или дописывает в существующий. 404 — объявления нет; 422 `errors.listing` — своё объявление или объявление не видно в каталоге; 422 `errors.body` — пусто/длиннее 2000.
  - `GET /conversations?page=` → paginated `ConversationSummary`, сортировка по времени последнего сообщения DESC, затем `id` DESC.
  - `GET /conversations/{id}` → `{"data": ConversationSummary & {messages: ChatMessage[]}}` (по возрастанию времени).
  - `GET /conversations/{id}/messages?after_id=` → `{"data": ChatMessage[]}` с `id > after_id`.
  - `POST /conversations/{id}/messages {body}` → 201 `{"data": ChatMessage}`; 422 `errors.body` — если `can_reply` ложно («The listing is no longer active.») или текст неверный.
  - `POST /conversations/{id}/read` → 204; ставит `read_at` входящим непрочитанным.
  - Чужой/несуществующий диалог → 404 везде.
  - `GET /me` → добавлено `unread_messages_count: int`.
  - `ConversationSummary = {id, role: "buyer" | "seller", listing: {id, title, cover_url, is_deleted}, counterpart: {id, name}, last_message: {body, created_at, is_mine} | null, unread_count, can_reply}`; `ChatMessage = {id, body, created_at, is_mine}`.
  - `can_reply` = объявление не удалено и `is_visible_in_catalog(now)`.
  - `app/messaging/conversations.py`: `async def start_or_continue(session, buyer: User, listing: Listing, body: str) -> Conversation`, `async def find_participant_conversation(session, user: User, conversation_id: str) -> Conversation` (404 иначе), `async def unread_count_for(session, user_id: int) -> int`.
  - `rate_limit.py`: `message_attempts = AttemptLimiter(max_attempts=30, window_seconds=60)` и зависимость `limit_message_attempts(user: CurrentUser)` (ключ — `user.id`), на оба POST с сообщениями; сброс в `conftest.py` рядом с `auth_attempts`.

- [ ] **Step 1: Написать падающие тесты** в `tests/test_conversations_api.py`:
  - `test_buyer_starts_conversation_and_seller_sees_it_unread` — покупатель пишет «Здравствуйте» → 201, `role == "buyer"`; продавец в `GET /conversations` видит 1 диалог с `unread_count == 1`, `role == "seller"`, `last_message.is_mine is False`; `GET /me` продавца — `unread_messages_count == 1`.
  - `test_second_message_to_same_listing_reuses_conversation` — два `POST /listings/{id}/messages` → одинаковый `data.id`, в диалоге 2 сообщения.
  - `test_author_cannot_message_own_listing` — 422, `"listing" in errors`.
  - `test_cannot_start_conversation_on_inactive_listing` — `status=SOLD` → 422 `listing`.
  - `test_message_body_is_trimmed_and_limited` — `"   "` → 422 `body`; `"x" * 2001` → 422 `body`; `"  hi  "` → сохраняется `"hi"`.
  - `test_outsider_gets_404_for_foreign_conversation` — третий пользователь: `GET /conversations/{id}`, `GET …/messages`, `POST …/messages`, `POST …/read` → все 404.
  - `test_reply_rejected_after_listing_deactivated` — диалог есть, объявление переводится в `SOLD` (или `deleted_at`) → `POST /conversations/{id}/messages` 422 `body`, `GET /conversations/{id}` → `can_reply is False`, история видна (Review Focus 5).
  - `test_polling_returns_only_newer_messages` — 3 сообщения, `after_id` = id первого → 2 сообщения.
  - `test_read_marks_only_incoming_messages` — продавец `POST …/read` → его `unread_count` 0; сообщения продавца у покупателя остаются непрочитанными.
  - `test_guest_gets_401` — `GET /conversations` без токена → 401.
- [ ] **Step 2: Запустить — падают.** Run: `docker compose exec backend pytest tests/test_conversations_api.py -v` — Expected: FAIL (404 на неизвестные пути).
- [ ] **Step 3: Реализовать** `app/messaging/conversations.py`, `app/api/conversations.py`, презентеры `conversation_summary(conversation, viewer_id, last_message, unread_count, now)` и `chat_message(message, viewer_id)`, поле в `/me`, лимитер. Модель ввода — pydantic `MessageInput(body: str)` с обрезкой и длиной 1–2000 через `ErrorBag.parse`. Последнее сообщение и непрочитанные для списка — одним запросом с подзапросами, без N+1.
- [ ] **Step 4: Запустить — проходят все тесты бэка.** Run: `docker compose exec backend pytest -v` — Expected: PASS.
- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "бэк: API переписки покупателя с продавцом"
```

---

### Task 3: Чат на фронте

**Files:**
- Create: `frontend/src/lib/api/messaging.ts`, `frontend/src/lib/actions/messaging.ts`, `frontend/src/app/messages/page.tsx` (+ css), `frontend/src/app/messages/[id]/page.tsx` (+ css), `frontend/src/components/chat/ConversationThread.tsx` (+ css), `frontend/src/components/chat/ContactSellerForm.tsx` (+ css)
- Modify: `frontend/src/lib/api/types.ts`, `frontend/src/lib/api/catalog.ts` (`getListing` с токеном), `frontend/src/app/listings/[id]/page.tsx`

**Interfaces:**
- Consumes: Task 1 (`requestApi`, `getSessionToken`, `getViewer`, `requireViewer`, `FormState`), Task 2 (API и формы `ConversationSummary`, `ChatMessage`).
- Produces:
  - `types.ts`: `ConversationSummary`, `ChatMessage`, `ConversationDetails = ConversationSummary & { messages: ChatMessage[] }` — поля как в Task 2.
  - `api/messaging.ts`: `getConversations(token: string, page: number): Promise<Paginated<ConversationSummary>>`, `getConversation(token: string, id: string): Promise<ConversationDetails>`.
  - `actions/messaging.ts`: `startConversation(listingId: number, prev: FormState, formData: FormData): Promise<FormState>` — без входа `redirect("/login?next=/listings/{id}")`, при успехе `redirect("/messages/{conversationId}")`; `sendMessage(conversationId: number, body: string): Promise<{ message: ChatMessage } | { error: string; canReply: boolean }>`; `pollMessages(conversationId: number, afterId: number): Promise<ChatMessage[]>` — берёт новые и вызывает `POST …/read`.
  - `getListing(id)` передаёт токен, если он есть (автору просмотр не засчитывается, снятое объявление ему видно).

- [ ] **Step 1: Страница объявления.** Блок «Написать продавцу» (`ContactSellerForm`): textarea (`maxLength=2000`) и кнопка «Отправить». Не показывается, если `viewer?.id === listing.author.id`. Гостю вместо формы — ссылка «Войти, чтобы написать продавцу» на `/login?next=/listings/{id}`. Ошибки `body`/`listing` — под полем. Пользовательская часть страницы — в `<Suspense>`.
- [ ] **Step 2: `/messages`.** `requireViewer("/messages")`; список строк: обложка (`ListingCover`), название (или «Объявление удалено»), имя собеседника, начало `last_message.body` (обрезка CSS), время (`formatDate`), бейдж `unread_count`, если `> 0`; строка — ссылка на `/messages/{id}`; пустой список — «Сообщений пока нет»; `Pagination` как в каталоге.
- [ ] **Step 3: `/messages/[id]`.** `requireViewer`; 404 бэка → `notFound()`. Сверху карточка объявления со ссылкой, ниже `ConversationThread` (клиентский): сообщения, свои справа; при монтировании и каждые 4000 мс, пока `document.visibilityState === "visible"`, вызывает `pollMessages` с id последнего сообщения и дописывает новые; форма отправки через `sendMessage`, при `canReply === false` форма заменяется плашкой «Объявление больше не активно». Если `can_reply` ложно изначально — сразу плашка. При открытии страница вызывает `POST …/read` (через `pollMessages(id, lastId)` при монтировании).
- [ ] **Step 4: Проверить сборку.** Run: `cd frontend && npm run build && npm run lint` — Expected: без ошибок.
- [ ] **Step 5: Проверить в браузере двумя пользователями** (обычное окно + приватное): покупатель пишет с объявления → попадает в диалог; у продавца в шапке «Сообщения 1», после открытия диалога бейдж исчезает при следующей навигации; ответ продавца появляется у покупателя без перезагрузки за ≤ 5 с; автор не видит формы на своём объявлении; перевести объявление в `sold` в базе при открытом диалоге и отправить сообщение → плашка «Объявление больше не активно», без ошибки страницы (Review Focus 5); чужой `/messages/{id}` → 404.
- [ ] **Step 6: Commit**

```bash
git add frontend/src
git commit -m "фронт: чат с продавцом и страница сообщений"
```

---

### Task 4: API избранного на бэке

**Files:**
- Create: `backend/app/api/favorites.py`, `backend/app/catalog/favorites.py`, `backend/tests/test_favorites_api.py`
- Modify: `backend/app/api/__init__.py`, `backend/app/api/listings.py`, `backend/app/presenters.py`

**Interfaces:**
- Consumes: модель `Favorite`, `CurrentUser`, `OptionalUser`, `LISTING_ID`.
- Produces:
  - `PUT /favorites/{listing_id}` → 204, идемпотентно (`INSERT … ON CONFLICT DO NOTHING`); 404 — объявления нет, оно удалено или не видно в каталоге; 422 `errors.listing` — своё объявление.
  - `DELETE /favorites/{listing_id}` → 204, идемпотентно (нет записи — тоже 204).
  - `GET /favorites?page=` → paginated `listing_summary` (+ `is_available: bool` = `is_visible_in_catalog(now)`), удалённые объявления не попадают, порядок `Favorite.created_at DESC, Favorite.id DESC`, `per_page` 24.
  - `app/catalog/favorites.py`: `async def favorite_listing_ids(session, user_id: int | None, listing_ids: Iterable[int]) -> set[int]` (пустое множество для гостя).
  - `presenters.listing_summary(listing, *, is_favorite: bool = False)` — добавлены ключи `is_favorite` и `author_id`; `presenters.listing_card(listing, *, is_favorite: bool = False)` — добавлен `is_favorite`.
  - `GET /listings` и `GET /listings/{id}` принимают `OptionalUser` и заполняют `is_favorite`.

- [ ] **Step 1: Написать падающие тесты** в `tests/test_favorites_api.py`:
  - `test_user_adds_and_removes_favorite` — `PUT` → 204, `GET /favorites` содержит объявление с `is_favorite is True`; `DELETE` → 204, список пуст.
  - `test_adding_twice_and_removing_missing_are_idempotent` — два `PUT` → в базе 1 запись; `DELETE` несуществующей → 204.
  - `test_cannot_favorite_own_listing` — 422 `listing`.
  - `test_cannot_favorite_hidden_listing` — черновик/удалённое → 404.
  - `test_favorites_list_marks_unavailable_and_skips_deleted` — избранное активное, проданное и удалённое (после добавления) → в списке 2, у проданного `is_available is False`; порядок — последнее добавленное первым.
  - `test_catalog_and_card_show_is_favorite_for_viewer` — `GET /listings` с токеном: у избранного `is_favorite is True`, у остальных `False`; без токена — все `False`; `GET /listings/{id}` — то же; в карточках каталога есть `author_id`.
  - `test_guest_gets_401_on_favorites`.
- [ ] **Step 2: Запустить — падают.** Run: `docker compose exec backend pytest tests/test_favorites_api.py -v` — Expected: FAIL.
- [ ] **Step 3: Реализовать** по интерфейсам.
- [ ] **Step 4: Запустить все тесты бэка.** Run: `docker compose exec backend pytest -v` — Expected: PASS (поправить старые проверки формы `listing_summary`, если они сравнивают словарь целиком).
- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "бэк: API избранного и признак is_favorite в объявлениях"
```

---

### Task 5: Признак бренда, курсы валют и демо-ноутбуки

**Files:**
- Modify: `backend/app/models/catalog.py` (`ListingAttribute.is_brand`), `backend/app/config.py`, `backend/app/seed/reference_data.py`, `backend/app/seed/demo_listings.py`, `backend/tests/test_seed.py`, `.env.example` (если там перечислены настройки бэка)
- Create: миграция в `backend/migrations/versions/` (autogenerate, «listing attribute brand flag»)

**Interfaces:**
- Produces:
  - `ListingAttribute.is_brand: Mapped[bool]`, `server_default=false()`.
  - `Settings.mdl_per_eur: Decimal = Decimal("19.50")`, `Settings.mdl_per_usd: Decimal = Decimal("17.80")` (env `MDL_PER_EUR`, `MDL_PER_USD`).
  - Сидер: `car-brand` и `phone-brand` получают `is_brand=True`; новая характеристика `laptop-brand` («Marca» / «Марка», варианты Acer, Asus, Dell, HP, Lenovo, Apple, `is_brand=True`), связана с рубрикой `laptops` (`is_required=True`, `is_filterable=True`, `position=0`).
  - `demo_listings.py`: `LAPTOP_PRICE_RANGES_MDL = {"Acer": (6000, 14000), "Asus": (6000, 14000), "HP": (6000, 14000), "Lenovo": (6000, 14000), "Dell": (8000, 18000), "Apple": (18000, 40000)}`; `async def seed_demo_laptops(session) -> None` — если в рубрике `laptops` ещё нет объявлений, создаёт по 3 объявления на бренд (`SELL`, `FIXED`, `MDL`, цена в диапазоне бренда, название «<Бренд> <модель>», значение `laptop-brand`, 1–2 картинки); вызывается из общего сидинга при каждом запуске.

- [ ] **Step 1: Написать падающие тесты** в `tests/test_seed.py`:
  - `test_brand_attributes_are_flagged` — после `seed_reference_data`: `car-brand`, `phone-brand`, `laptop-brand` — `is_brand is True`, `mileage` — `False`; у `laptops` есть обязательная фильтруемая `laptop-brand` с 6 вариантами.
  - `test_demo_laptops_have_brand_prices_and_seed_is_repeatable` — сидинг (справочники + демо) дважды подряд: в `laptops` 18 объявлений, у каждого значение `laptop-brand`, цена Apple ≥ 18000, остальных ≤ 18000; вариантов `laptop-brand` по-прежнему 6.
- [ ] **Step 2: Запустить — падают.** Run: `docker compose exec backend pytest tests/test_seed.py -v` — Expected: FAIL.
- [ ] **Step 3: Поле модели + миграция.** Run: `docker compose exec backend alembic revision --autogenerate -m "listing attribute brand flag"`, проверить, что миграция добавляет только `is_brand` с `server_default false`; `docker compose exec backend alembic upgrade head`.
- [ ] **Step 4: Настройки и сидер** по интерфейсам.
- [ ] **Step 5: Запустить все тесты бэка.** Run: `docker compose exec backend pytest -v` — Expected: PASS. Затем `docker compose exec backend python -m app.seed` на базе разработки — без ошибок, в «Ноутбуках» появились объявления.
- [ ] **Step 6: Commit**

```bash
git add backend .env.example
git commit -m "бэк: признак бренда у характеристик, курсы валют, демо-ноутбуки"
```

---

### Task 6: Персональный порядок выдачи

**Files:**
- Create: `backend/app/catalog/personalized_order.py`, `backend/tests/test_personalized_catalog_api.py`
- Modify: `backend/app/catalog/listing_search.py`, `backend/app/api/listings.py`

**Interfaces:**
- Consumes: Task 4 (`OptionalUser` в `search_listings`), Task 5 (`ListingAttribute.is_brand`, `settings.mdl_per_eur/usd`).
- Produces:
  - `CatalogSearchParams.sort: CatalogSort | None = None`; `_sort_order(None)` = как `newest`.
  - `catalog_listings_query(session, search, viewer_id: int | None = None) -> Select[tuple[Listing]]` — если `viewer_id` есть и `search.params.sort is None`, порядок = `personalized_order(viewer_id)`; иначе как раньше. Проверка валюты для `price_*` не меняется.
  - `personalized_order.py`: `def price_in_mdl(price: ColumnElement, currency: ColumnElement) -> ColumnElement[Decimal | None]` (CASE по валюте; `NULL`, если цены/валюты нет или цена ≤ 0); `def personalized_order(viewer_id: int) -> list[ColumnElement]` → `[round(relevance, 1).desc(), Listing.published_at.desc(), Listing.id.desc()]`.

Алгоритм (`relevance`), так как сигнатура его не определяет:

```text
favorites_f = избранное viewer_id, объявление не удалено (статус любой)
price_profile(category_id, offer_type) = min(price_in_mdl), max(price_in_mdl) по favorites_f с ценой
brand_profile(category_id, offer_type, option_id) = варианты характеристик с is_brand у favorites_f
has_profile = есть строка в favorites_f с той же (category_id, offer_type), что у объявления

lo = min / 1.2, hi = max * 1.2, p = price_in_mdl(объявления)
closeness = 0                                    если not has_profile, p IS NULL или нет ценового диапазона
          = 1                                    если lo <= p <= hi
          = greatest(0, 1 - ln(p / hi) / ln 2)   если p > hi
          = greatest(0, 1 - ln(lo / p) / ln 2)   если p < lo
brand_bonus = 0.3, если has_profile и у объявления есть вариант из brand_profile его (category_id, offer_type), иначе 0
relevance = closeness + brand_bonus
```

Профиль — коррелированные подзапросы или LEFT JOIN на агрегаты; фильтры каталога и `paginate` (он вызывает `order_by(None)` для подсчёта) должны продолжать работать.

- [ ] **Step 1: Написать падающие тесты** в `tests/test_personalized_catalog_api.py`. Общая подготовка: рубрика с характеристикой-брендом (`is_brand=True`, варианты Acer/Dell/Apple), пользователь с токеном, избранное — Acer за 10 000 MDL (`SELL`). Объявления выдачи (все `SELL`, `MDL`, публикуются в порядке, где самое новое — Apple): Acer 11 000, Dell 11 000, Dell 16 000, Apple 25 000.
  - `test_favorites_reorder_catalog_by_price_and_brand` — `GET /listings?category=…` с токеном: Acer 11 000 раньше Dell 11 000, Dell 11 000 раньше Dell 16 000, Apple 25 000 последним (само избранное тоже в выдаче со своей оценкой 1.3 — на порядок проверяемых это не влияет).
  - `test_eur_price_is_compared_in_mdl` — объявление 600 EUR (= 11 700 MDL при курсе по умолчанию) стоит выше Dell 16 000 и ниже Acer 11 000.
  - `test_explicit_newest_sort_ignores_favorites` — `sort=newest` → Apple первым (Review Focus 1).
  - `test_guest_gets_newest_order` — без токена → Apple первым.
  - `test_buy_favorite_does_not_shape_sell_results` — избранное только `BUY` за 25 000 → выдача `SELL` идёт по новизне.
  - `test_removed_favorite_stops_affecting_order` — после `DELETE /favorites/{id}` → по новизне.
  - `test_personalized_pages_do_not_overlap` — 7 объявлений, `per_page=3`: объединение страниц 1–3 = все id, без повторов (Review Focus 2).
  - `test_filters_still_apply_with_personalization` — фильтр по бренду Dell с токеном → только Dell, Dell 11 000 раньше Dell 16 000.
- [ ] **Step 2: Запустить — падают.** Run: `docker compose exec backend pytest tests/test_personalized_catalog_api.py -v` — Expected: FAIL (порядок по новизне).
- [ ] **Step 3: Реализовать** `personalized_order.py` и подключение в `listing_search.py` / `search_listings`.
- [ ] **Step 4: Запустить все тесты бэка.** Run: `docker compose exec backend pytest -v` — Expected: PASS.
- [ ] **Step 5: Commit**

```bash
git add backend
git commit -m "бэк: персональный порядок каталога по избранному"
```

---

### Task 7: Избранное на фронте и сортировка «По умолчанию»

**Files:**
- Create: `frontend/src/lib/api/favorites.ts`, `frontend/src/lib/actions/favorites.ts`, `frontend/src/components/FavoriteButton.tsx` (+ css), `frontend/src/app/favorites/page.tsx` (+ css)
- Modify: `frontend/src/lib/api/types.ts`, `frontend/src/lib/api/catalog.ts`, `frontend/src/components/ListingGrid.tsx` (+ css), `frontend/src/components/CatalogFilters.tsx`, `frontend/src/app/categories/[slug]/page.tsx`, `frontend/src/app/listings/[id]/page.tsx`, `frontend/src/app/page.tsx`

**Interfaces:**
- Consumes: Task 1 (`getSessionToken`, `getViewer`, `requireViewer`, `safeNextPath`), Task 4 (API, `is_favorite`, `author_id`, `is_available`), Task 6 (поведение при отсутствии `sort`).
- Produces:
  - `types.ts`: `ListingSummary` += `is_favorite: boolean; author_id: number; is_available?: boolean`; `Listing` += `is_favorite: boolean`.
  - `searchListings(query: URLSearchParams, token?: string | null)`; `api/favorites.ts`: `getFavorites(token: string, page: number): Promise<Paginated<ListingSummary>>`.
  - `actions/favorites.ts`: `setFavorite(listingId: number, favorite: boolean, returnPath: string): Promise<void>` — без входа `redirect("/login?next=" + encodeURIComponent(safeNextPath(returnPath)))`; `PUT`/`DELETE` на бэк.
  - `FavoriteButton({ listingId, initialFavorite, returnPath }: { listingId: number; initialFavorite: boolean; returnPath: string })` — клиентский, сердечко с `aria-pressed` и подписью «В избранное» / «Убрать из избранного», оптимистичное переключение (`useOptimistic`/`useTransition`), при ошибке возвращается прежнее состояние.
  - `ListingGrid` получает `viewerId?: number | null` и `returnPath?: string`; кнопка — соседом `Link` внутри `li` (не вложена в ссылку), не показывается при `listing.author_id === viewerId`.

- [ ] **Step 1: Сортировка.** В `CatalogFilters` пункты: `""` → «По умолчанию» (первым), `"newest"` → «Новые», дальше цены; значение `newest` больше не превращается в пустое. На главной `LatestListings` передаёт `sort: "newest"`.
- [ ] **Step 2: Каталог и карточка.** Страница рубрики берёт токен (`getSessionToken`) внутри уже существующего `<Suspense>` и передаёт в `searchListings`, `viewerId` и `returnPath` (текущий путь с query) — в `ListingGrid`. На странице объявления — `FavoriteButton` рядом с ценой, кроме своих объявлений.
- [ ] **Step 3: `/favorites`.** `requireViewer("/favorites")`; `ListingGrid` с избранным, на недоступных — плашка «Недоступно» поверх обложки; пусто — «В избранном пока ничего нет»; `Pagination`.
- [ ] **Step 4: Проверить сборку.** Run: `cd frontend && npm run build && npm run lint` — Expected: без ошибок.
- [ ] **Step 5: Проверить в браузере** тестовым пользователем на засеянной базе: гость жмёт сердечко → вход → возврат на ту же страницу; добавить Acer ~10 000 MDL из «Ноутбуков», вернуться в рубрику с «По умолчанию» → вверху Acer и бренды за похожую цену, Apple внизу; выбрать «Новые» → порядок по дате (Review Focus 1); убрать из избранного → порядок снова по дате; `/favorites` показывает добавленное, проданное помечено «Недоступно»; на своём объявлении сердечка нет; главная выглядит как раньше.
- [ ] **Step 6: Commit**

```bash
git add frontend/src
git commit -m "фронт: избранное, сердечки на карточках, сортировка по умолчанию"
```

---

### Task 8: Документация и итоговая проверка

**Files:**
- Modify: `CLAUDE.md`, `backend/CLAUDE.md`

- [ ] **Step 1: Дописать коротко** (без пересказа кода): в `backend/CLAUDE.md` — что бэк ведёт избранное, переписку покупателя с продавцом и подстраивает порядок каталога под избранное вошедшего пользователя (курсы MDL задаются настройками `MDL_PER_EUR`/`MDL_PER_USD`); в корневом `CLAUDE.md` в разделе фронта — что вход хранится в httpOnly-cookie, а запросы с токеном идут только из серверных компонентов и действий.
- [ ] **Step 2: Полная проверка.** Run: `docker compose exec backend pytest -v` и `cd frontend && npm run build && npm run lint` — Expected: всё зелёное.
- [ ] **Step 3: Commit**

```bash
git add CLAUDE.md backend/CLAUDE.md
git commit -m "docs: чат, избранное и персональная выдача"
```
