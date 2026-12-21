# PizzaLab — веб-приложение пиццерии «Тесто & Томат»

**Версия:** 1.0.0  
**Автор:** Ленчевский Владимир Артёмович **Группа:** 453501
**Назначение:** учебный проект для выполнения лабораторных работ 1–5 по анализу требований, тестированию ПО, API/UI/security и нагрузочному тестированию.

## 1. Назначение и пользователи

PizzaLab — адаптивное веб-приложение небольшого сервиса доставки пиццы. Посетитель просматривает меню и стоимость доставки; клиент регистрируется, входит, собирает заказ, подтверждает и оплачивает его, просматривает историю; сотрудник пиццерии последовательно меняет производственные и доставочные статусы заказа.

**Целевые пользователи:**

- посетитель сайта — просмотр меню и условий доставки;
- клиент — регистрация, оформление и отслеживание собственных заказов;
- сотрудник — просмотр заказов и перевод их по этапам приготовления/доставки.

## 2. Стек технологий

| Слой | Технологии |
|---|---|
| Backend / REST API | Python 3.13, FastAPI, Pydantic |
| ORM / БД | SQLAlchemy 2.x, SQLite (локально); PostgreSQL подключается через `DATABASE_URL` |
| Frontend | HTML5, CSS3, JavaScript ES2022 без сборщика |
| Авторизация | Bearer-токен, SHA-256-хеш токена в БД, PBKDF2-HMAC-SHA256 для паролей |
| Модульные и интеграционные тесты | pytest, HTTPX, SQLite, `httpx.MockTransport` |
| UI-автотесты | Playwright, Page Object |
| Покрытие | pytest-cov / coverage.py |
| Нагрузочное тестирование | собственный асинхронный сценарий на HTTPX; график matplotlib |
| API-коллекция | Postman Collection v2.1, Newman |

## 3. Архитектура

```mermaid
flowchart TD
    Browser[Браузер: HTML / CSS / JS] -->|HTTPS / REST JSON| API[FastAPI: app/main.py]
    API --> Auth[AuthService]
    API --> Catalog[SQLAlchemy: Pizza]
    API --> Orders[OrderService]
    API --> Payment[PaymentGateway]
    Auth --> DB[(SQLite / SQLAlchemy)]
    Catalog --> DB
    Orders --> DB
    Payment --> Demo[Демо-платёж mock://demo]
    Payment --> External[Внешний HTTP API /v1/charges]
    API --> Logs[Логи операций и ошибок]
    Tests[pytest + Playwright] --> API
    Tests --> DB
    Tests --> Stub[HTTPX MockTransport]
```

### Модули и ответственность

| Модуль | Ответственность |
|---|---|
| `app/main.py` | фабрика FastAPI, маршруты, зависимости, обработка ошибок, безопасное логирование |
| `app/config.py` | конфигурация через переменные окружения |
| `app/db.py` | модели User, AccessToken, Pizza, Order, OrderItem; engine/session factory |
| `app/schemas.py` | Pydantic-схемы и ограничения входных данных |
| `app/errors.py` | доменные исключения и HTTP-коды |
| `app/seed.py` | демонстрационное меню и учётная запись сотрудника |
| `app/services/security.py` | хеширование паролей, выпуск и хеширование токенов |
| `app/services/auth.py` | регистрация, вход, проверка и отзыв токена |
| `app/services/orders.py` | расчёт доставки, создание заказа, контроль владельца, машина состояний |
| `app/services/payment.py` | адаптер платёжного провайдера и обработка ошибок HTTP |
| `app/templates/index.html` | клиентская разметка |
| `app/static/styles.css` | адаптивная вёрстка |
| `app/static/app.js` | меню, корзина, формы, заказ и история |
| `tests/unit/` | изолированные проверки логики и сервисов |
| `tests/integration/` | API, SQLite, авторизация, переходы, IDOR, HTTP-заглушки |
| `tests/ui/` | Playwright Page Object и UI-сценарии |
| `docs/` | SRS, планы, чек-лист, тест-кейсы, отчёты, скриншоты, трассируемость |
| `postman/` | коллекция REST API |
| `scripts/` | нагрузочный прогон и статический анализ |

## 4. Пользовательские функции

1. Просмотр меню и карточки пиццы.
2. Регистрация и вход клиента.
3. Расчёт стоимости доставки по зоне.
4. Добавление нескольких позиций в корзину и оформление заказа.
5. Подтверждение заказа и тестовая оплата.
6. Просмотр списка собственных заказов.
7. Отмена заказа до оплаты.
8. Работа сотрудника: просмотр заказов и последовательное продвижение статусов до доставки.

## 5. Точки интеграции

- **База данных:** SQLite-файл `pizzalab.db` в рабочем каталоге. Таблицы создаются при запуске приложения; сидирование не добавляет дубликаты. Для другой СУБД меняется `DATABASE_URL`.
- **Платёжный сервис:** `PaymentGateway` отправляет `POST /v1/charges` с `order_id`, `amount`, `currency`, `customer`. По умолчанию включён локальный `mock://demo`, чтобы приложение запускалось без внешнего аккаунта. Для HTTP-провайдера задайте `PAYMENT_GATEWAY_URL=https://...`; ответы провайдера должны содержать `status=succeeded` и `payment_id`.
- **Тестовая заглушка:** интеграционные тесты используют `httpx.MockTransport`; реальные платежи не выполняются.
- **Файловая система:** статические файлы UI, favicon, отчёты покрытия, JSON/PNG отчёты и скриншоты хранятся в репозитории. Логи направляются в stdout/stderr.

## 6. Сборка и запуск

Требуется Python 3.11+ (проект проверен на Python 3.13).

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

**Windows PowerShell:**

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

Откройте http://127.0.0.1:8000. Документация API: http://127.0.0.1:8000/api/docs. Favicon: `/favicon.ico`.

Демонстрационная учётная запись сотрудника: `staff@pizzalab.com` / `StaffDemo2026!`.

**Переменные окружения:**

| Переменная | Значение по умолчанию | Назначение |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./pizzalab.db` | строка подключения SQLAlchemy |
| `TOKEN_TTL_HOURS` | `12` | срок действия токена |
| `PAYMENT_GATEWAY_URL` | `mock://demo` | демо-режим или URL реального тестового провайдера |
| `LOG_LEVEL` | `INFO` | уровень логирования |

## 7. Запуск тестов

```bash
pip install -r requirements-dev.txt
playwright install chromium firefox webkit

pytest -q
pytest --cov=app --cov-branch --cov-config=.coveragerc \
  --cov-report=term-missing --cov-report=html:docs/reports/coverage-html \
  --cov-report=xml:docs/reports/coverage.xml \
  --junitxml=docs/reports/junit.xml
```

Тесты используют отдельную временную SQLite-БД на каждый тест; порядок запуска не влияет на результат. Платёжный HTTP-вызов заменяется `MockTransport`. UI-сценарии выполняются в Chromium, Firefox и WebKit (Safari engine) против реального backend, запущенного на `127.0.0.1:8000`.

## 8. Статическая проверка

```bash
python scripts/lint.py
ruff check .
node --check app/static/app.js
```

`ruff.toml` содержит конфигурацию Ruff, `requirements-dev.txt` — зависимость ruff. Результат зафиксирован в `docs/reports/static-analysis.md`.

## 9. Нагрузочное тестирование

Запустите приложение, затем во втором терминале:

```bash
python scripts/load_test.py --base-url http://127.0.0.1:8000
```

Сценарий последовательно создаёт этапы от 1 до 150 виртуальных пользователей, выполняет `GET /api/health`, `/api/pizzas`, `/api/pizzas/1`, выдерживает паузу 0,02 секунды между итерациями и фиксирует throughput, среднее, p95, максимум и ошибки. JSON и график записываются в `docs/reports/`.

## 10. Postman

Импортируйте `postman/PizzaLab.postman_collection.json` в Postman. У коллекции задан `baseUrl=http://127.0.0.1:8000`; запускайте запросы в порядке коллекции, так как токены и идентификаторы сохраняются в collection variables. Коллекция включает позитивные и негативные проверки, цепочку логина, проверку IDOR и последовательность статусов.

Запуск коллекции в Newman:

```bash
newman run postman/PizzaLab.postman_collection.json \
  --reporters cli,json,html,junit \
  --reporter-json-export docs/reports/newman-report.json \
  --reporter-html-export docs/reports/newman-report.html \
  --reporter-junit-export docs/reports/postman-junit.xml \
  | tee docs/reports/newman-output.txt
```

Последний зафиксированный прогон: 39 запросов, 46 проверок, 0 упавших assertions. Результаты: `newman-output.txt`, `newman-report.json`, `newman-report.html`, `postman-junit.xml`.

## 11. Документы лабораторных работ

### Задание 1 — Описание проекта и требования
- [`README.md`](README.md) — описание проекта: название, назначение, пользователи, стек, архитектура, модули, интеграции, запуск.
- [`docs/SRS.md`](docs/SRS.md) — бизнес-требования (5 BR), 8 use case с PlantUML-диаграммой, 20 FR, 7 NFR, Mermaid-диаграмма состояний заказа.
- [`docs/requirements-verification.md`](docs/requirements-verification.md) — способ проверки каждого требования и сверка с приложением; все FR-01…FR-20 и NFR-01…NFR-07 — PASS.
- [`ISSUES.md`](ISSUES.md) — реестр дефектов: BUG-001 (`.local` → `.com`) с expected/actual, шагами, severity Medium, priority P1, исправлением и статусом Closed.
- Диаграмма состояний заказа `[*] → CREATED → CONFIRMED → PAID → PREPARING → BAKING → READY → DELIVERING → DELIVERED → [*]`, ветки `CANCELLED` — в [`docs/SRS.md`](docs/SRS.md) раздел 6.

### Задание 2 — Тестирование и покрытие
- [`tests/unit/test_security.py`](tests/unit/test_security.py) — PBKDF2-хеширование, проверка пароля, случайные токены, детерминированный hash_token.
- [`tests/unit/test_order_service.py`](tests/unit/test_order_service.py) — параметризованные тарифы доставки (CENTER/center/SUBURB/REMOTE), создание заказа, snapshot, негативные кейсы, state machine, терминальные состояния.
- [`tests/unit/test_payment.py`](tests/unit/test_payment.py) — HTTP-заглушка `MockTransport`, отклонённый платёж, demo-режим.
- [`tests/integration/test_api.py`](tests/integration/test_api.py) — интеграционные и сценарные тесты: регистрация, логин, профиль, logout, каталог, заказ, IDOR, оплата, полный staff lifecycle, логирование без секретов.
- [`tests/ui/page_objects.py`](tests/ui/page_objects.py), [`tests/ui/test_ui.py`](tests/ui/test_ui.py) — Playwright + Page Object: desktop, mobile, сценарий оплаты.
- [`docs/reports/coverage.txt`](docs/reports/coverage.txt) — отчёт покрытия: **96.81%**, `46 passed`, порог 70% пройден.
- [`docs/reports/coverage.xml`](docs/reports/coverage.xml) — машиночитаемый отчёт покрытия.
- [`docs/reports/coverage-html/index.html`](docs/reports/coverage-html/index.html) — HTML-отчёт покрытия.
- [`docs/reports/junit.xml`](docs/reports/junit.xml) — JUnit-отчёт pytest: **46 passed, 0 failures, 0 errors**.

### Задание 3 — Тест-план и ручные/сценарные проверки
- [`docs/test-plan.md`](docs/test-plan.md) — цели, scope in/out с FR/NFR, стратегия (модульный, интеграционный, сценарный, API, UI, системный, нагрузочный, статический), критерии Entry/Acceptance/Suspend/Resume/Exit, метрики с формулами.
- [`docs/checklist.md`](docs/checklist.md) — чек-лист FR-01…FR-20 с позитивными (P) и негативными (N) проверками, сгруппированный по модулям A–E; NFR-01…NFR-07.
- [`docs/test-cases.md`](docs/test-cases.md) — 30 тест-кейсов TC-01…TC-30 со всеми атрибутами (ID, приоритет, требование, модуль, заглавие, исходные данные, шаги, ожидаемый/фактический результат, статус PASS).
- [`docs/evidence/ui-home-desktop.png`](docs/evidence/ui-home-desktop.png) — скриншот главной и меню desktop.
- [`docs/evidence/ui-order-paid.png`](docs/evidence/ui-order-paid.png) — скриншот оплаченного заказа.
- [`docs/evidence/ui-mobile.png`](docs/evidence/ui-mobile.png) — скриншот мобильного viewport 390×844.
- [`docs/evidence/ui-firefox-desktop.png`](docs/evidence/ui-firefox-desktop.png) — скриншот Firefox desktop.
- [`docs/evidence/ui-webkit-mobile.png`](docs/evidence/ui-webkit-mobile.png) — скриншот WebKit mobile.
- [`ISSUES.md`](ISSUES.md) — BUG-001: краткое/подробное описание, expected/actual, FR-05/FR-19, шаги, 100% воспроизводимость, Medium/P1, симптом 422 / `KeyError: access_token`, workaround, исправление, ретест, Closed.

### Задание 4 — UI, API и безопасность
- [`docs/compatibility-security.md`](docs/compatibility-security.md) раздел 1 — матрица «проверка × браузер»: 11 проверок × Chrome desktop / Chrome mobile / Firefox / WebKit — все PASS; доказательства — 5 PNG в `docs/evidence/`.
- [`docs/compatibility-security.md`](docs/compatibility-security.md) раздел 2 — SEC-01…SEC-08: 401 без авторизации, IDOR → 404, customer → staff 403, 503 → 502 без стека/SQL/путей, PBKDF2, SHA-256 токена в БД, logout → 401, логи без секретов.
- [`postman/PizzaLab.postman_collection.json`](postman/PizzaLab.postman_collection.json) — коллекция v2.1: 39 запросов, позитивные/негативные, связывание через collection variables (`customerToken`, `staffToken`, `attackerToken`, `orderId`, `pizzaId`).
- [`docs/reports/newman-output.txt`](docs/reports/newman-output.txt) — консольный вывод Newman: 39 requests, 46 assertions, 0 failed, total run 4s.
- [`docs/reports/newman-report.json`](docs/reports/newman-report.json) — JSON-отчёт Newman.
- [`docs/reports/newman-report.html`](docs/reports/newman-report.html) — HTML-отчёт Newman.
- [`docs/reports/postman-junit.xml`](docs/reports/postman-junit.xml) — JUnit-отчёт Newman: 39 requests, 46 assertions, 0 failures.
- [`tests/ui/page_objects.py`](tests/ui/page_objects.py), [`tests/ui/test_ui.py`](tests/ui/test_ui.py) — Playwright + Page Object: независимые данные, явные ожидания, скриншот при падении, UI против реального backend.

### Задание 5 — Производительность, статический анализ, трассируемость
- [`docs/load-test-plan-results.md`](docs/load-test-plan-results.md) разделы 1–3 — план нагрузки: цели NFR-01 (10 VU, p95 ≤500 ms, error ≤1%), профиль (health/catalog/detail, think time 0.02s, 1/10/25/50/100/150 VU), виды (базовый, нагрузочный, стрессовый), критерии деградации.
- [`scripts/load_test.py`](scripts/load_test.py) — нагрузочный сценарий: HTTPX AsyncClient, `asyncio.gather`, JSON + график matplotlib.
- [`docs/reports/load-results.json`](docs/reports/load-results.json) — машиночитаемые результаты: все 6 этапов, RPS, mean, median, p95, max, errors 0%.
- [`docs/reports/load-response.png`](docs/reports/load-response.png) — график зависимости времени отклика от числа пользователей.
- [`docs/load-test-plan-results.md`](docs/load-test-plan-results.md) разделы 4–5 — таблица результатов, точка деградации **100 VU** (p95 786.12 ms), throughput ~300 RPS, гипотеза узкого места (sync FastAPI + threadpool + SQLite) и рекомендации.
- [`ruff.toml`](ruff.toml) — конфигурация Ruff.
- [`docs/reports/static-analysis.md`](docs/reports/static-analysis.md) — отчёт статического анализа: Ruff 0 errors/0 warnings, compileall OK, `node --check` OK; исправлены 4×I001 и 5×E702.
- [`docs/reports/lint-output.txt`](docs/reports/lint-output.txt) — вывод AST-линтера: 23 Python-файла, 0 errors, 0 warnings.
- [`docs/reports/node-check.txt`](docs/reports/node-check.txt) — вывод `node --check`: OK.
- [`docs/traceability-matrix.md`](docs/traceability-matrix.md) — матрица трассируемости BR/FR/NFR ↔ TC ↔ артефакты; покрытие 20/20 FR = 100%, 15/15 high-priority = 100%, 30/30 TC PASS, 46 pytest; требования без тестов — нет; TC-30 — артефакт Задания 4; риск BUG-001 на FR-05/FR-19.

### Вспомогательные документы
- [`docs/lab-map.md`](docs/lab-map.md) — карта соответствия каждому пункту заданий 1–5.
- [`условие.txt`](условие.txt) — исходное задание.
- [`docs/reports/coverage-html/index.html`](docs/reports/coverage-html/index.html) — HTML-отчёт покрытия.

## 12. Структура репозитория

```text
PizzaLab/
├── app/                     # веб-приложение и API
├── tests/                   # unit, integration, UI + Page Object
├── docs/                    # требования, планы и отчёты
│   ├── evidence/            # скриншоты браузерных прогонов
│   └── reports/             # coverage, JUnit, load JSON/PNG, Newman
├── postman/                 # API-коллекция
├── scripts/                 # нагрузочный тест и lint
├── README.md
├── ISSUES.md
├── requirements*.txt
├── pytest.ini
├── .coveragerc
└── ruff.toml
```