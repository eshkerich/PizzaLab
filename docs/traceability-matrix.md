# Матрица трассируемости — PizzaLab

**Объём:** бизнес-требования BR-01…BR-05, функциональные FR-01…FR-20, нефункциональные NFR-01…NFR-07, тест-кейсы TC-01…TC-30, автоматизированный набор pytest.

## 1. Бизнес-требования

| Бизнес-требование | Связанные FR/NFR | Проверки | Артефакты |
|---|---|---|---|
| BR-01 — единое приложение выбора и заказа | FR-01, FR-02, FR-08, FR-09, FR-10, FR-11, FR-14, FR-15; NFR-04 | TC-02, TC-03, TC-09–TC-11, TC-14–TC-15, TC-24–TC-26 | README, SRS, UI, API collection |
| BR-02 — персональные данные заказов | FR-03–FR-07, FR-12, FR-13, FR-19; NFR-02, NFR-03 | TC-04–TC-08, TC-12–TC-13, TC-22–TC-23 | API, AuthService, OrderService, SECURITY report |
| BR-03 — жизненный цикл заказа | FR-14–FR-18; NFR-06 | TC-14–TC-21 | State diagram, OrderService, integration tests |
| BR-04 — корректный расчёт суммы | FR-08–FR-11 | TC-09–TC-11 | OrderService, API tests |
| BR-05 — проверяемость качества | FR-20; NFR-01, NFR-07 | TC-23, TC-28–TC-30; 46 automated tests | pytest, coverage, load, lint reports |

## 2. Трассировка функциональных требований

| Требование | Приоритет | Тест-кейсы | Прочие свидетельства | Дефекты | Статус |
|---|---|---|---|---|---|
| FR-01 Каталог доступных пицц | H | TC-01, TC-02, TC-24 | `GET /api/pizzas`; UI catalog | — | Covered |
| FR-02 Карточка пиццы | M | TC-03 | `GET /api/pizzas/{id}` | — | Covered |
| FR-03 Регистрация | H | TC-04, TC-05 | POST `/api/auth/register` | — | Covered |
| FR-04 Хеш пароля | H | TC-06 | PBKDF2-HMAC-SHA256 | — | Covered |
| FR-05 Вход / токен | H | TC-04, TC-07 | POST `/api/auth/login` | BUG-001 | Covered / defect closed |
| FR-06 Logout | M | TC-08 | POST `/api/auth/logout` | — | Covered |
| FR-07 Профиль | H | TC-04, TC-07, TC-08 | GET `/api/me` | — | Covered |
| FR-08 Тариф доставки | M | TC-09 | GET `/api/delivery/estimate` | — | Covered |
| FR-09 Создание заказа | H | TC-10, TC-11 | POST `/api/orders` | — | Covered |
| FR-10 Валидация позиций | H | TC-11 | Pydantic validators + OrderService | — | Covered |
| FR-11 Расчёт итоговой суммы | H | TC-10 | subtotal + delivery_fee | — | Covered |
| FR-12 Список заказов владельца | H | TC-12 | GET `/api/orders` | — | Covered |
| FR-13 Проверка владельца / IDOR | H | TC-13 | owner filter in query | — | Covered |
| FR-14 Checkout | H | TC-14 | CREATED → CONFIRMED | — | Covered |
| FR-15 Платёж | H | TC-15, TC-16, TC-17 | PaymentGateway + HTTP stub | — | Covered |
| FR-16 Отмена неоплаченного заказа | M | TC-18 | POST `/api/orders/{id}/cancel` | — | Covered |
| FR-17 Staff lifecycle | H | TC-20 | PATCH staff status | BUG-001 | Covered / defect closed |
| FR-18 Terminal states | H | TC-19, TC-21 | `ALLOWED_TRANSITIONS` | — | Covered |
| FR-19 Разграничение staff | H | TC-20, TC-22 | `staff_user` dependency | BUG-001 | Covered / defect closed |
| FR-20 Логирование событий | M | TC-23 | logger in routes/services | — | Covered |

## 3. Трассировка нефункциональных требований

| Требование | Тест-кейсы | Результат | Ограничения |
|---|---|---|---|
| NFR-01 Performance | TC-29 | PASS: при 10 VU p95=28.95 ms, errors=0%; деградация с 100 VU | Один локальный процесс/SQLite; read-heavy сценарий. |
| NFR-02 Security: пароли/токены | TC-06–TC-08, TC-23 | PASS | Базовая проверка, не полноценный pentest. |
| NFR-03 IDOR | TC-13 | PASS | Проверено двумя test accounts. |
| NFR-04 Responsive UI | TC-24–TC-26 | PASS в Chromium | — |
| NFR-05 Browser compatibility | TC-27 | PASS | Chromium, Firefox, WebKit desktop/mobile. |
| NFR-06 Payment failure handling | TC-17 | PASS | Внешний провайдер заменён HTTP stub. |
| NFR-07 Maintainability / static quality | TC-28 | PASS | Ruff 0 ошибок, Node check OK. |

## 4. Расчёт покрытия

### Покрытие функциональных требований тест-кейсами

- `N_FR = 20` — количество функциональных требований FR-01…FR-20.
- `N_FR_covered = 20` — количество требований, имеющих хотя бы один тест-кейс.

`Coverage_FR = N_FR_covered / N_FR × 100% = 20 / 20 × 100% = 100%`.

### Покрытие требований высокого приоритета

В SRS высокий приоритет назначен 15 FR (FR-01, FR-03, FR-04, FR-05, FR-07, FR-09, FR-10, FR-11, FR-12, FR-13, FR-14, FR-15, FR-17, FR-18, FR-19). Все 15 имеют хотя бы один PASS-тест-кейс: `15/15 × 100% = 100%`.

### Выполнение описанных тест-кейсов

- Всего описано: 30.
- Имеют фактический статус: 30/30 = 100% выполнения.
- PASS: 30/30 = 100%.
- Отдельный автоматизированный набор pytest содержит 46 тестов; все тесты итогового прогона прошли (100%).

Покрытие кода рассчитывается отдельно coverage.py; точное значение и исключённые каталоги указаны в `reports/coverage.txt` и `.coveragerc`.

## 5. Требования без тестов и тесты без FR

| Проверка | Результат | Действие |
|---|---|---|
| FR без тест-кейса | Нет: все 20 FR связаны с TC. | Не требуется. |
| FR высокого приоритета без теста | Нет: 15/15 имеют PASS TC. | Не требуется. |
| Тест-кейс без FR | TC-30 проверяет структуру и готовность к импорту Postman Collection, то есть артефакт лабораторной работы, а не бизнес-функцию. | Оставлен намеренно для верификации deliverable ЛР4. |
| Тест-кейсы по нефункциональным/проектным требованиям | TC-27, TC-28, TC-29 относятся к NFR-05/NFR-07/NFR-01; TC-01 также проверяет стартовый smoke/NFR-07. | Не являются избыточными. |

## 6. Анализ риска по дефектам

BUG-001 затрагивал сразу два требования — FR-05 (вход сотрудника) и FR-19 (доступ сотрудника к staff API). Это общая зона риска **аутентификации и ролевой модели**: если сотрудник не может войти, его рабочие сценарии фактически недоступны. На эту зону стоит сохранять регрессионный end-to-end тест полного жизненного цикла. Дефект исправлен, повторный тест прошёл.

| Требование | Найденные дефекты | Риск |
|---|---:|---|
| FR-05 | 1 | Высокий до исправления: авторизация сотрудника не могла пройти. |
| FR-19 | 1 (тот же BUG-001) | Высокий до исправления: недоступна часть функций сотрудника. |
| Остальные FR | 0 | Нет дефектов в зафиксированном прогоне. |

Дефектный показатель: `D_fixed_medium / D_medium = 1/1 = 100%`; открытых High/Critical дефектов нет.