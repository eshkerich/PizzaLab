# Совместимость клиентской части и базовые проверки безопасности

## 1. Матрица совместимости «проверка × браузер»

Проверки выполнены в Chromium 144.0.7559.96 (Chrome/Chromium), Firefox 135 и WebKit (Safari engine) через Playwright. Для каждого движка проверены desktop и mobile viewport.

| Проверка | Chrome / Chromium desktop | Chrome / Chromium mobile viewport | Firefox | Safari / WebKit |
|---|---|---|---|---|
| Целостность основных блоков / hero / menu grid | PASS | PASS | PASS | PASS |
| Выравнивание карточек и сетки | PASS | PASS (одна колонка на узком экране) | PASS | PASS |
| Текст в карточках, короткие/длинные описания | PASS (seeded menu) | PASS (seeded menu) | PASS | PASS |
| Адаптивность 1440×1000 / 390×844 | PASS | PASS | PASS | PASS |
| Кликабельность кнопки добавления | PASS | PASS (touch emulation context) | PASS | PASS |
| Переход логотипа на `/` | PASS (проверен href) | PASS (проверен href) | PASS | PASS |
| Фокус полей ввода | PASS | PASS | PASS | PASS |
| Favicon | PASS (`/favicon.ico`, HTTP 200) | PASS | PASS | PASS |
| Ошибки 404 для основных static/API ресурсов | PASS | PASS | PASS | PASS |
| Ошибки JavaScript Console | PASS | PASS | PASS | PASS |
| Горизонтальная прокрутка | PASS | PASS (`scrollWidth <= clientWidth + 2`) | PASS | PASS |

**Доказательства:** `evidence/ui-home-desktop.png`, `evidence/ui-order-paid.png`, `evidence/ui-mobile.png`, `evidence/ui-firefox-desktop.png`, `evidence/ui-webkit-mobile.png`.

## 2. Базовые проверки безопасности

| ID | Проверка | Шаги | Ожидаемый результат | Фактический результат |
|---|---|---|---|---|
| SEC-01 | Защищённая зона без авторизации | GET `/api/me`, GET `/api/orders`, POST `/api/orders` без Authorization | 401, данные не возвращаются | PASS: все три сценария вернули 401. |
| SEC-02 | Подмена ID (IDOR) | Пользователь A создаёт заказ; пользователь B запрашивает GET и POST cancel с ID пользователя A | Доступ запрещён; API не раскрывает существование чужого заказа | PASS: оба запроса B получают 404. |
| SEC-03 | Ролевое ограничение | Customer token вызывает GET/PATCH staff API | 403; staff token имеет доступ | PASS: customer получает 403; staff получает 200. |
| SEC-04 | Утечка деталей ошибок | Платёжный stub возвращает 503 с полем `internal`; API отвечает клиенту | В ответе нет стека, внутренних полей, SQL и локальных путей | PASS: 502 с нейтральным `Платёжный сервис временно недоступен`; upstream body не раскрыт. |
| SEC-05 | Защита паролей | Проверить сохранённое значение и compare правильного/неправильного пароля | PBKDF2 hash + соль; пароль не хранится открыто | PASS: `SecurityService` применяет PBKDF2-HMAC-SHA256 и уникальную соль. |
| SEC-06 | Хранение токенов | Получить Bearer и проверить значение в таблице AccessToken | В БД хранится SHA-256-хеш, а не исходный токен | PASS: `AuthService` использует `SecurityService.hash_token`. |
| SEC-07 | Logout | Отозвать токен; повторить защищённый GET | 401 после logout | PASS. |
| SEC-08 | Логирование | Выполнить вход и создать заказ; исследовать caplog | В логах есть ID/событие, отсутствуют пароль и bearer token | PASS: подтверждено автоматическим тестом. |

### Замечания по безопасности / production hardening

- Демо-аккаунт сотрудника и пароль в README предназначены только для локального запуска. В production сидирование необходимо отключить и использовать индивидуальную учётную запись/секрет.
- Клиент хранит токен в `sessionStorage`; это ограничивает срок хранения текущей вкладкой/сессией, но при XSS токен может быть прочитан. Для production предпочтителен подход с HttpOnly/Secure/SameSite cookie, CSP и строгой политикой origin.
- В production обязательны HTTPS, security headers, ограничение частоты входа, секрет-менеджмент и настройка CORS по whitelist.
- Выполнены базовые проверки, но полноценный penetration test и SAST/DAST не входят в этот прогон.

## 3. Условия проведения проверки

1. Кроссбраузерные прогоны выполнены через Playwright в Chromium, Firefox и WebKit (Safari engine); mobile viewport эмулирован через device descriptors.
2. UI Playwright выполняется против реального backend на `127.0.0.1:8000`; API-ответы не подменяются.
3. Postman Collection v2.1 исполнена официальным Newman: 39 запросов и 46 assertions, 0 ошибок; JSON/HTML/JUnit-отчёты сохранены.