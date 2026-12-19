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

- [`docs/SRS.md`](docs/SRS.md) — бизнес-, пользовательские, функциональные и нефункциональные требования, use case, диаграммы.
- [`docs/requirements-verification.md`](docs/requirements-verification.md) — способ проверки каждого требования и сверка с приложением.
- [`docs/test-plan.md`](docs/test-plan.md) — цели, стратегия, области, критерии, метрики.
- [`docs/checklist.md`](docs/checklist.md) — положительные и отрицательные проверки по каждому FR.
- [`docs/test-cases.md`](docs/test-cases.md) — 30 подробных тест-кейсов с данными, шагами, ожидаемыми и фактическими результатами.
- [`docs/compatibility-security.md`](docs/compatibility-security.md) — совместимость UI, API/security-проверки.
- [`docs/load-test-plan-results.md`](docs/load-test-plan-results.md) — профиль, прогон, измерения, график и анализ узкого места.
- [`docs/traceability-matrix.md`](docs/traceability-matrix.md) — связи BR/FR/NFR ↔ тест-кейсы ↔ артефакты и расчёт покрытия.
- [`docs/lab-map.md`](docs/lab-map.md) — карта соответствия каждому пункту ЛР1–ЛР5.
- [`условие.txt`](условие.txt) — исходное задание, включённое в архив.
- [`ISSUES.md`](ISSUES.md) — история найденных дефектов и исправлений.
- [`docs/reports/coverage.txt`](docs/reports/coverage.txt) — отчёт покрытия (96.81%).
- [`docs/reports/junit.xml`](docs/reports/junit.xml) — JUnit-отчёт pytest (46 passed).
- [`docs/reports/load-results.json`](docs/reports/load-results.json) — машиночитаемые результаты нагрузки.
- [`docs/reports/load-response.png`](docs/reports/load-response.png) — график времени отклика.
- [`docs/reports/static-analysis.md`](docs/reports/static-analysis.md) — отчёт Ruff/compileall/node.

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