# Отчёт статической проверки кода

**Дата прогона:** 2026-12-20  
**Инструменты:** Ruff, `compileall`, `node --check`.

## Выполненные проверки

| Проверка | Команда | Результат |
|---|---|---|
| Ruff (lint + import order + style) | `ruff check .` | 0 errors, 0 warnings. |
| Компиляция Python | `python -m compileall app tests scripts` | OK. |
| JavaScript syntax | `node --check app/static/app.js` | OK. |

## Найденные нарушения и исправления

При первом прогоне Ruff выявил 4 нарушения `I001` (порядок импортов) в `app/main.py`, `scripts/load_test.py`, `tests/integration/test_api.py`, `tests/ui/test_ui.py` и 5 нарушений `E702` (несколько операторов через `;`) в `tests/unit/test_order_service.py`. Все исправлены: импорты упорядочены, строки разбиты. Повторный `ruff check .` — `All checks passed!`.

## Воспроизведение

```bash
pip install -r requirements-dev.txt
ruff check .
python -m compileall app tests scripts
node --check app/static/app.js
```