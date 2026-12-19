# Верификация требований — PizzaLab

**Объект:** рабочая версия приложения 1.0.0.  
**Методы:** инспекция исходного кода/схемы БД, модульный тест, интеграционный тест, сценарный API-тест, UI-тест в Chromium/Firefox/WebKit, нагрузочный прогон, статический анализ.

Статусы: **PASS** — требование реализовано и проверено. В методе проверки указано наблюдаемое действие и ожидаемый результат; требований без проверяемого метода не оставлено.

## 1. Функциональные требования

| ID | Метод проверки | Фактическая проверка / тест | Результат | Примечание |
|---|---|---|---|---|
| FR-01 | API: GET каталога, сравнение доступных позиций и структуры | `test_catalog_returns_seeded_pizzas_and_fields`, `test_catalog_filters_unavailable_pizzas`; UI `test_ui_catalog_layout_navigation_and_assets` | PASS | Каталог отсортирован по ID, недоступные позиции скрываются по умолчанию. |
| FR-02 | GET по существующему и несуществующему ID | `test_catalog_detail_and_missing_item` | PASS | 200 / 404. |
| FR-03 | POST register, повторный email и невалидные поля | `test_register_login_and_profile`, `test_duplicate_registration_is_conflict`, `test_invalid_registration_is_rejected` | PASS | Уникальность email проверяется БД. |
| FR-04 | Анализ записи пароля и проверка verify_password | `test_password_hash_is_not_plaintext_and_can_be_verified`, `test_password_verification_rejects_wrong_password` | PASS | PBKDF2-HMAC-SHA256 и случайная соль. |
| FR-05 | POST login: валидные/невалидные учётные данные | `test_register_login_and_profile`, `test_wrong_credentials_and_unauthorized_access_are_rejected` | PASS | Выдаётся случайный Bearer-токен. |
| FR-06 | POST logout, затем GET me с прежним токеном | `test_logout_revokes_token` | PASS | Токен удаляется из таблицы. |
| FR-07 | GET me без токена и с валидным токеном | `test_register_login_and_profile`, `test_wrong_credentials_and_unauthorized_access_are_rejected` | PASS | Пароль и его хеш в ответ не включены. |
| FR-08 | GET estimate для CENTER/SUBURB/REMOTE и неизвестной зоны | `test_delivery_estimate_has_zone_and_eur_fee`, параметризованные `test_delivery_fee_for_supported_zones` | PASS | Тарифы 2.00 / 4.50 / 7.00 EUR. |
| FR-09 | POST orders с корректной позицией | `test_create_order_calculates_amount_and_lists_it`, `test_order_creation_calculates_total_and_snapshots_items` | PASS | Создан `CREATED`. |
| FR-10 | Пустой список, неизвестный ID и количество вне диапазона | `test_order_creation_rejects_invalid_item_and_unknown_pizza` | PASS | 422 для схемы/количества, 404 для неизвестной пиццы. |
| FR-11 | Сравнить total с subtotal + delivery_fee | `test_create_order_calculates_amount_and_lists_it`, `test_order_creation_calculates_total_and_snapshots_items` | PASS | Расчёт выполняется сервером. |
| FR-12 | Создать заказ и проверить GET orders для владельца | `test_create_order_calculates_amount_and_lists_it` | PASS | В список включён только user_id текущего клиента. |
| FR-13 | Два пользователя: запрос заказа и отмены чужого ID | `test_idor_is_blocked_for_foreign_order` | PASS | Чужой заказ скрыт ответом 404. |
| FR-14 | Последовательность CREATED → CONFIRMED и повторный переход | `test_customer_checkout_payment_and_full_staff_lifecycle`, `test_order_can_be_cancelled_before_payment` | PASS | Недопустимый повторный переход отклоняется. |
| FR-15 | Успешный stub платежа, отклонённый платёж и HTTP 503 | `test_payment_gateway_uses_http_stub_and_sends_expected_payload`, `test_payment_gateway_rejects_declined_payment`, `test_payment_gateway_failure_is_sanitized` | PASS | При ошибке шлюза заказ не переводится в PAID. |
| FR-16 | Отмена до оплаты и попытка отмены после терминального состояния | `test_order_can_be_cancelled_before_payment`, `test_transition_rejects_forbidden_state_pairs` | PASS | Допускается только CREATED/CONFIRMED. |
| FR-17 | Полная последовательность через staff API | `test_customer_checkout_payment_and_full_staff_lifecycle` | PASS | PREPARING → BAKING → READY → DELIVERING → DELIVERED. |
| FR-18 | Попытка выйти из DELIVERED/CANCELLED | `test_state_machine_has_terminal_states`, `test_transition_rejects_forbidden_state_pairs` | PASS | Терминальные статусы не имеют исходящих переходов. |
| FR-19 | Клиент вызывает staff API, затем сотрудник | `test_customer_cannot_call_staff_api`, `test_customer_checkout_payment_and_full_staff_lifecycle` | PASS | 403 для клиента; 200 для сотрудника. |
| FR-20 | Перехват логов ключевых операций; проверить отсутствие секретов | `test_important_operations_are_logged_without_secrets`; инспекция logger вызовов | PASS | Логируются user/order IDs, пароль и bearer-токен не записываются. |

## 2. Нефункциональные требования

| ID | Метод проверки | Фактический результат | Статус |
|---|---|---|---|
| NFR-01 | Нагрузочный прогон 1/10/25/50/100/150 VU; p95 и error rate | На целевой нагрузке 10 VU p95=28.95 мс, ошибок 0%; деградация по принятому порогу впервые отмечена на 100 VU. | PASS |
| NFR-02 | Проверить формат password hash, хранение hash token, запросы без/с токеном | PBKDF2-хеш; токен в БД — SHA-256-хеш; API защищает данные. | PASS |
| NFR-03 | Два клиента и подмена order_id | Чужое чтение и отмена дают 404. | PASS |
| NFR-04 | Chromium 1440×1000 и мобильный viewport 390×844; проверить scrollWidth/clientWidth | UI-тесты прошли; горизонтального переполнения не обнаружено. | PASS |
| NFR-05 | Запуск визуальных проверок в Chrome, Firefox, Safari (WebKit) и mobile | Chromium, Firefox и WebKit desktop/mobile — PASS. | PASS |
| NFR-06 | Платёжный HTTP stub возвращает 503 с секретным payload; проверить ответ и статус заказа | Клиент получает безопасное сообщение `502`; тело upstream и traceback не раскрываются; переход в PAID не выполняется. | PASS |
| NFR-07 | Инспекция модулей, Ruff, compileall, Node syntax check | 23 Python-файла; 0 ошибок / 0 предупреждений; JavaScript проходит `node --check`. | PASS |

## 3. Сверка требований с приложением

Все функциональные требования FR-01–FR-20 реализованы в текущей версии; для каждого указаны наблюдаемые API/сервисные проверки и связанные тесты. В ходе начального интеграционного прогона выявлена проблема демонстрационной учётной записи сотрудника: адрес с доменом `.local` не проходил валидатор `EmailStr` при входе. Адрес заменён на `staff@pizzalab.com`; регрессионный сценарий полного перехода заказа прошёл. Дефект зарегистрирован и закрыт в `ISSUES.md` как BUG-001.

## 4. Заключение

Функциональная спецификация проверяема и согласована с текущей реализацией. Функциональное покрытие требованиями тест-кейсов — 20/20 (100%). Покрытие кода — 96.81% (см. `reports/coverage.txt` и HTML-отчёт). Кроссбраузерная проверка выполнена в Chromium, Firefox и WebKit. Postman-коллекция исполнена официальным Newman: 39 запросов, 46 assertions, 0 ошибок.