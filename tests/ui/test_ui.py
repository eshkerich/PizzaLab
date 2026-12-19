from __future__ import annotations

import json
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright

from tests.ui.page_objects import HomePage

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app"
STORAGE_PATCH = (
    "Object.defineProperty(window, 'sessionStorage', { value: { getItem: () => null, "
    "setItem: () => {}, removeItem: () => {} }, configurable: true });"
)
EVIDENCE = ROOT / "docs" / "evidence"

PIZZAS = [
    {"id": 1, "name": "Маргарита", "description": "Томатный соус, моцарелла, базилик", "price": 10.9, "is_available": True},
    {"id": 2, "name": "Пепперони", "description": "Пикантная пепперони, моцарелла, томатный соус", "price": 12.5, "is_available": True},
    {"id": 3, "name": "Четыре сыра", "description": "Моцарелла, горгонзола, пармезан, чеддер", "price": 13.9, "is_available": True},
    {"id": 4, "name": "Гавайская", "description": "Курица, ананас, моцарелла", "price": 12.2, "is_available": True},
    {"id": 5, "name": "Вегетарианская", "description": "Перец, оливки, грибы, лук, томаты", "price": 11.8, "is_available": True},
    {"id": 6, "name": "Мясная", "description": "Бекон, ветчина, салями, говядина", "price": 14.5, "is_available": True},
]

MOCK_BACKEND = r"""
(() => {
  const state = { user: null, token: null, orders: [], nextId: 1 };
  window.fetch = async (input, options = {}) => {
    const path = new URL(typeof input === 'string' ? input : input.url, 'http://ui.test').pathname;
    const method = (options.method || 'GET').toUpperCase();
    const body = options.body ? JSON.parse(options.body) : {};
    let status = 200, data = {};
    if (path === '/api/pizzas' && method === 'GET') data = __PIZZAS__;
    else if (path === '/api/auth/register' && method === 'POST') {
      state.user = { id: 101, email: body.email, full_name: body.full_name, role: 'customer' };
      data = state.user; status = 201;
    } else if (path === '/api/auth/login' && method === 'POST') {
      state.token = 'ui-test-token';
      if (!state.user) state.user = { id: 101, email: body.email, full_name: 'UI Customer', role: 'customer' };
      data = { access_token: state.token, token_type: 'bearer', user: state.user };
    } else if (path === '/api/me' && method === 'GET') {
      if (!state.token) { status = 401; data = { detail: 'Требуется авторизация' }; }
      else data = state.user;
    } else if (path === '/api/orders' && method === 'GET') {
      data = state.orders;
    } else if (path === '/api/orders' && method === 'POST') {
      const items = body.items.map(item => {
        const pizza = __PIZZAS__.find(p => p.id === item.pizza_id);
        return { pizza_id: item.pizza_id, pizza_name: pizza.name, quantity: item.quantity, unit_price: pizza.price };
      });
      const subtotal = items.reduce((sum, item) => sum + item.unit_price * item.quantity, 0);
      const order = {
        id: state.nextId++, user_id: 101, address: body.address, status: 'CREATED', subtotal,
        delivery_fee: 2, total: subtotal + 2, items,
        created_at: new Date().toISOString(), updated_at: new Date().toISOString()
      };
      state.orders.unshift(order); data = order; status = 201;
    } else if (/^\/api\/orders\/\d+\/checkout$/.test(path) && method === 'POST') {
      const order = state.orders[0]; order.status = 'CONFIRMED'; data = order;
    } else if (/^\/api\/orders\/\d+\/pay$/.test(path) && method === 'POST') {
      const order = state.orders[0]; order.status = 'PAID'; data = { ...order, payment_id: `ui-pay-${order.id}` };
    } else if (path === '/api/auth/logout' && method === 'POST') {
      state.token = null; state.user = null; status = 204; data = null;
    } else { status = 404; data = { detail: 'Not found' }; }
    return new Response(status === 204 ? null : JSON.stringify(data), { status, headers: { 'Content-Type': 'application/json' } });
  };
})();
"""


@pytest.fixture
def browser_page():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        launch_args = {"headless": True, "args": ["--no-sandbox", "--no-proxy-server"]}
        chromium_path = __import__("os").getenv("CHROMIUM_PATH")
        if chromium_path:
            launch_args["executable_path"] = chromium_path
        browser = playwright.chromium.launch(**launch_args)
        page = browser.new_page(viewport={"width": 1440, "height": 1000}, device_scale_factor=1)
        html = (APP / "templates" / "index.html").read_text(encoding="utf-8")
        html = html.replace('<link rel="stylesheet" href="/static/styles.css">', "")
        html = html.replace('<script defer src="/static/app.js"></script>', "")
        page.set_content(html, wait_until="load")
        css = (APP / "static" / "styles.css").read_text(encoding="utf-8").split("\n", 1)[1]
        page.add_style_tag(content=css)
        mock = MOCK_BACKEND.replace("__PIZZAS__", json.dumps(PIZZAS, ensure_ascii=False))
        page.add_script_tag(content=mock)
        page.add_script_tag(content=STORAGE_PATCH)
        page.add_script_tag(path=str(APP / "static" / "app.js"))
        expect(page.locator(".pizza-card").first).to_be_visible(timeout=5000)
        yield page
        browser.close()


def test_ui_catalog_layout_navigation_and_assets(browser_page):
    page = browser_page
    HomePage(page).open()
    expect(page.get_by_role("heading", name="Горячая пицца. Большие планы.")).to_be_visible()
    expect(page.locator(".pizza-card")).to_have_count(6)
    expect(page.get_by_test_id("brand-home")).to_have_attribute("href", "/")
    page.screenshot(path=str(EVIDENCE / "ui-home-desktop.png"), full_page=True)
    assert page.locator("#menu-grid").is_visible()


def test_ui_customer_can_register_create_and_pay_order(browser_page):
    page = browser_page
    home = HomePage(page).open()
    home.register("UI Customer", "ui-customer@example.com", "UiStrongPass123")
    home.add_first_pizza()
    home.checkout("Damrak 1, Amsterdam")
    expect(page.locator("#order-list")).to_contain_text("Заказ №")
    expect(page.locator("#order-list")).to_contain_text("PAID")
    page.evaluate("window.scrollTo(0, 0)")
    page.screenshot(path=str(EVIDENCE / "ui-order-paid.png"), full_page=True)


def test_ui_mobile_layout_has_no_horizontal_overflow():
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as playwright:
        launch_args = {"headless": True, "args": ["--no-sandbox", "--no-proxy-server"]}
        chromium_path = __import__("os").getenv("CHROMIUM_PATH")
        if chromium_path:
            launch_args["executable_path"] = chromium_path
        browser = playwright.chromium.launch(**launch_args)
        page = browser.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
        html = (APP / "templates" / "index.html").read_text(encoding="utf-8")
        html = html.replace('<link rel="stylesheet" href="/static/styles.css">', "")
        html = html.replace('<script defer src="/static/app.js"></script>', "")
        page.set_content(html, wait_until="load")
        css = (APP / "static" / "styles.css").read_text(encoding="utf-8").split("\n", 1)[1]
        page.add_style_tag(content=css)
        page.add_script_tag(content=MOCK_BACKEND.replace("__PIZZAS__", json.dumps(PIZZAS, ensure_ascii=False)))
        page.add_script_tag(content=STORAGE_PATCH)
        page.add_script_tag(path=str(APP / "static" / "app.js"))
        expect(page.locator(".pizza-card").first).to_be_visible(timeout=5000)
        metrics = page.evaluate("({width: document.documentElement.clientWidth, scroll: document.documentElement.scrollWidth})")
        assert metrics["scroll"] <= metrics["width"] + 2
        page.screenshot(path=str(EVIDENCE / "ui-mobile.png"), full_page=True)
        browser.close()
