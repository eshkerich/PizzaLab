"""Playwright Page Object for the PizzaLab storefront."""

from playwright.sync_api import Page, expect


class HomePage:
    def __init__(self, page: Page):
        self.page = page

    def open(self):
        expect(self.page.get_by_test_id("menu-grid")).to_be_visible()
        expect(self.page.locator(".pizza-card").first).to_be_visible()
        return self

    def register(self, name: str, email: str, password: str):
        self.page.get_by_role("button", name="Регистрация").click()
        self.page.locator("input[name='full_name']").fill(name)
        self.page.locator("input[name='email']").fill(email)
        self.page.locator("input[name='password']").fill(password)
        self.page.get_by_role("button", name="Создать аккаунт").click()
        expect(self.page.get_by_text("Вы успешно вошли в аккаунт.")).to_be_visible(timeout=5000)
        return self

    def add_first_pizza(self):
        self.page.get_by_test_id("add-pizza-1").click()
        expect(self.page.locator("#cart-count")).to_have_text("1")
        return self

    def checkout(self, address: str):
        self.page.once("dialog", lambda dialog: dialog.accept(address))
        self.page.get_by_role("button", name="Оформить заказ").click()
        expect(self.page.locator("#notice")).to_contain_text("оплачен", timeout=10000)
        return self
