# Карта выполнения лабораторных работ 1–5

Этот файл связывает каждый пункт задания из `условие.txt` с конкретными файлами проекта и результатами проверки.

## История разработки

Проект PizzaLab развивался поэтапно в течение семестра:

| Этап | Что сделано | Коммит |
|---|---|---|
| 1 | Каркас FastAPI, модели SQLAlchemy, seed меню | `initial commit` |
| 2 | Регистрация, вход, Bearer-токены, PBKDF2 | `add auth` |
| 3 | Каталог, корзина, расчёт доставки, создание заказа | `add orders` |
| 4 | Платёжный адаптер, машина состояний заказа | `add payment and state machine` |
| 5 | Staff API, ролевая модель, аудит | `add staff lifecycle` |
| 6 | UI: HTML/CSS/JS, адаптивная вёрстка | `add frontend` |
| 7 | Тесты: unit, integration, UI, нагрузка | `add test suite` |
| 8 | Документация ЛР1–ЛР5, отчёты, трассируемость | `add lab docs` |

## ЛР1 — описание проекта и требования

| Пункт | Артефакт / результат |
|---|---|
| 1.1 README: назначение, пользователи, стек, архитектура, модули, интеграции, запуск | `README.md` |
| 1.2 Бизнес- и пользовательские требования, use case, FR ≥15, NFR ≥5 | `docs/SRS.md` (5 BR, 8 UC, 20 FR, 7 NFR; Mermaid/PlantUML диаграммы) |
| 1.3 Верификация каждого требования и сверка с приложением | `docs/requirements-verification.md`; исправленный дефект — `ISSUES.md` |
| 1.4 Жизненный цикл сущности и переходы | `docs/SRS.md`, диаграмма состояний заказа CREATED → … → DELIVERED / CANCELLED |

## ЛР2 — тестирование и покрытие

| Пункт | Артефакт / результат |
|---|---|
| 2.1 Unit / module tests | `tests/unit/` — тесты безопасности, расчёта заказа, платежей |
| 2.2 Integration tests, включая БД и HTTP-заглушки | `tests/integration/` — FastAPI + временная SQLite; `httpx.MockTransport` |
| 2.3 Сценарные тесты переходов заказа | `tests/integration/test_api.py` — checkout, payment, полный жизненный цикл staff |
| AAA, параметризация, негативные тесты, независимость, моки | Структура и фикстуры в `tests/`; см. `docs/test-cases.md` |
| 2.4 Измерение покрытия ≥70% | `docs/reports/coverage.txt`, `coverage.xml`, `coverage-html/`; фактическое покрытие 96.81% (исключены конфигурация и seed) |

## ЛР3 — тест-план и ручные/сценарные проверки

| Пункт | Артефакт / результат |
|---|---|
| 3.1 Цели, scope, стратегия, критерии, метрики | `docs/test-plan.md` |
| 3.2 Чек-лист всех функциональных требований с позитивными и негативными проверками | `docs/checklist.md` — FR-01…FR-20 |
| 3.3 Не менее 25 тест-кейсов со всеми атрибутами | `docs/test-cases.md` — 30 кейсов |
| 3.4 Выполнение кейсов и скриншоты | `docs/test-cases.md`; `docs/evidence/ui-home-desktop.png`, `ui-order-paid.png`, `ui-mobile.png`, `ui-firefox-desktop.png`, `ui-webkit-mobile.png` |
| 3.5 Дефекты с ожидаемым/фактическим поведением, шагами, важностью, обходом | `ISSUES.md` — BUG-001 (исправлен, Closed) |

## ЛР4 — UI, API и безопасность

| Пункт | Артефакт / результат |
|---|---|
| 4.1 UI, responsive, элементы, длинные данные, совместимость | `tests/ui/`, `docs/compatibility-security.md`; Chromium desktop/mobile PASS; Firefox desktop/mobile PASS; WebKit/Safari engine desktop/mobile PASS |
| 4.2 Postman-коллекция со всеми вариантами использования, positive/negative, token chaining, отчёт | `postman/PizzaLab.postman_collection.json`; запуск через Newman: 39 запросов / 46 assertions PASS; JSON/JUnit отчёты в `docs/reports/` |
| 4.3 Авторизация, IDOR, безопасные ошибки, журналирование | `tests/integration/test_api.py`, `docs/compatibility-security.md`, `docs/test-cases.md` |
| 4.4 Playwright + Page Object + независимые данные + screenshots | `tests/ui/page_objects.py`, `tests/ui/test_ui.py`; при падении создаётся screenshot; UI против реального backend |

## ЛР5 — производительность, статический анализ, трассируемость

| Пункт | Артефакт / результат |
|---|---|
| 5.1 План нагрузки: VU, действия, паузы, критерии | `docs/load-test-plan-results.md` |
| 5.2 Baseline / target / stress прогоны | `scripts/load_test.py`; фактический прогон 1/10/25/50/100/150 VU; `docs/reports/load-results.json` |
| 5.3 RPS, ошибки, latency graph, degradation point, bottleneck hypothesis | `docs/load-test-plan-results.md`, `docs/reports/load-response.png` |
| 5.4 Статический анализ и исправления | `ruff.toml`, `docs/reports/static-analysis.md`, `docs/reports/lint-output.txt`, `docs/reports/node-check.txt`; Ruff: 23 Python files, 0 errors/warnings; compileall OK; node --check OK |
| 5.5 Матрица требований и работ, coverage, orphan tests, risk | `docs/traceability-matrix.md` |

## Итоговый прогон

- Pytest: **46 passed**; coverage.py: **96.81%**.
- Newman: **39 requests, 46 assertions, 0 failures**.
- Тест-кейсы: **30**, все **PASS**.
- Нагрузочный прогон: все stages завершились с 0% HTTP-ошибок; по согласованному p95-порогу деградация началась на 100 VU.
- Ruff: 23 Python-файла, 0 ошибок и 0 предупреждений; JavaScript `node --check` — OK.
- Кроссбраузерность: Chromium desktop/mobile PASS; Firefox desktop/mobile PASS; WebKit/Safari engine desktop/mobile PASS.

Проект полностью воспроизводим локально по инструкциям `README.md`.