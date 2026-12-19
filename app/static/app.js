const API = '/api';
let token = sessionStorage.getItem('pizzalab_token') || '';
let user = null;
let menu = [];
let cart = new Map();
let authMode = 'login';
const money = value => `€${Number(value).toFixed(2)}`;
const byId = id => document.getElementById(id);

async function api(path, options = {}) {
  const headers = { 'Content-Type': 'application/json', ...(options.headers || {}) };
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(`${API}${path}`, { ...options, headers });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(data.detail || `Ошибка запроса (${response.status})`);
  return data;
}
function notice(message, isError = true) {
  byId('notice').textContent = message;
  byId('notice').style.color = isError ? 'var(--tomato)' : 'var(--olive)';
}
function renderMenu() {
  const grid = byId('menu-grid'); grid.replaceChildren();
  const icons = ['🍅','🌶️','🧀','🍍','🫒','🥓'];
  menu.forEach((pizza, index) => {
    const card = document.createElement('article'); card.className = 'pizza-card'; card.dataset.testid = `pizza-${pizza.id}`;
    const top = document.createElement('div'); top.className = 'pizza-card-top';
    const icon = document.createElement('span'); icon.className = 'pizza-emoji'; icon.textContent = icons[index % icons.length];
    const badge = document.createElement('span'); badge.className = 'eyebrow'; badge.textContent = index === 0 ? 'КЛАССИКА' : (index === 2 ? 'ХИТ' : 'FRESH');
    top.append(icon, badge);
    const title = document.createElement('h3'); title.textContent = pizza.name;
    const desc = document.createElement('p'); desc.textContent = pizza.description;
    const bottom = document.createElement('div'); bottom.className = 'pizza-card-bottom';
    const price = document.createElement('span'); price.className = 'price'; price.textContent = money(pizza.price);
    const add = document.createElement('button'); add.className = 'add-button'; add.type = 'button'; add.textContent = '+'; add.setAttribute('aria-label', `Добавить ${pizza.name}`); add.dataset.testid = `add-pizza-${pizza.id}`;
    add.addEventListener('click', () => addToCart(pizza.id));
    bottom.append(price, add); card.append(top, title, desc, bottom); grid.append(card);
  });
}
function addToCart(pizzaId) {
  cart.set(pizzaId, (cart.get(pizzaId) || 0) + 1); renderCart();
}
function renderCart() {
  const lines = byId('cart-lines'); lines.replaceChildren(); let subtotal = 0; let count = 0;
  if (!cart.size) { const empty = document.createElement('p'); empty.className = 'muted'; empty.textContent = 'Пока здесь пусто. Самое время выбрать пиццу.'; lines.append(empty); }
  cart.forEach((quantity, id) => {
    const pizza = menu.find(item => item.id === id); if (!pizza) return;
    subtotal += pizza.price * quantity; count += quantity;
    const line = document.createElement('div'); line.className = 'cart-line';
    const label = document.createElement('span'); label.textContent = `${pizza.name} × ${quantity}`;
    const right = document.createElement('span'); right.textContent = money(pizza.price * quantity);
    const remove = document.createElement('button'); remove.type = 'button'; remove.textContent = 'Убрать'; remove.addEventListener('click', () => { cart.delete(id); renderCart(); });
    right.append(' ', remove); line.append(label, right); lines.append(line);
  });
  byId('cart-count').textContent = String(count); byId('cart-subtotal').textContent = money(subtotal); byId('checkout-button').disabled = cart.size === 0;
}
function setAuthMode(mode) {
  authMode = mode; byId('show-login').classList.toggle('active', mode === 'login'); byId('show-register').classList.toggle('active', mode === 'register');
  byId('name-wrap').classList.toggle('hidden', mode !== 'register'); byId('auth-submit').textContent = mode === 'login' ? 'Войти' : 'Создать аккаунт';
  byId('auth-form').elements.password.autocomplete = mode === 'login' ? 'current-password' : 'new-password'; notice('');
}
async function refreshOrders() {
  const orders = await api('/orders'); const box = byId('order-list'); box.replaceChildren();
  if (!orders.length) { const empty = document.createElement('p'); empty.className = 'muted'; empty.textContent = 'У вас пока нет заказов.'; box.append(empty); return; }
  orders.forEach(order => {
    const card = document.createElement('div'); card.className = 'order-card';
    const head = document.createElement('div'); head.className = 'order-card-head';
    const id = document.createElement('span'); id.textContent = `Заказ №${order.id}`;
    const status = document.createElement('span'); status.className = 'status'; status.textContent = order.status;
    const detail = document.createElement('p'); detail.textContent = `${order.items.map(item => `${item.pizza_name} × ${item.quantity}`).join(', ')} · ${money(order.total)}`;
    head.append(id, status); card.append(head, detail); box.append(card);
  });
}
function renderAccount() {
  byId('auth-area').classList.toggle('hidden', Boolean(user)); byId('signed-area').classList.toggle('hidden', !user);
  if (user) { byId('signed-name').textContent = user.full_name; byId('signed-email').textContent = user.email; refreshOrders().catch(error => notice(error.message)); }
}
async function restoreSession() {
  if (!token) return;
  try { user = await api('/me'); renderAccount(); }
  catch { token = ''; sessionStorage.removeItem('pizzalab_token'); }
}
byId('show-login').addEventListener('click', () => setAuthMode('login'));
byId('show-register').addEventListener('click', () => setAuthMode('register'));
byId('auth-form').addEventListener('submit', async event => {
  event.preventDefault(); const data = Object.fromEntries(new FormData(event.currentTarget).entries());
  try {
    if (authMode === 'register') await api('/auth/register', { method: 'POST', body: JSON.stringify(data) });
    const result = await api('/auth/login', { method: 'POST', body: JSON.stringify({ email: data.email, password: data.password }) });
    token = result.access_token; user = result.user; sessionStorage.setItem('pizzalab_token', token); renderAccount(); notice('Вы успешно вошли в аккаунт.', false);
  } catch (error) { notice(error.message); }
});
byId('logout-button').addEventListener('click', async () => {
  try { await api('/auth/logout', { method: 'POST' }); } catch { /* local logout must still work */ }
  token = ''; user = null; sessionStorage.removeItem('pizzalab_token'); renderAccount(); notice('Вы вышли из аккаунта.', false);
});
byId('cart-jump').addEventListener('click', () => byId('cart').scrollIntoView({ behavior: 'smooth' }));
byId('checkout-button').addEventListener('click', async () => {
  if (!user) { byId('account').scrollIntoView({ behavior: 'smooth' }); notice('Сначала войдите или создайте аккаунт.'); return; }
  const address = window.prompt('Введите адрес доставки (улица, дом, квартира):'); if (!address) return;
  const items = [...cart.entries()].map(([pizza_id, quantity]) => ({ pizza_id, quantity }));
  try {
    const order = await api('/orders', { method: 'POST', body: JSON.stringify({ address, zone: 'CENTER', items }) });
    await api(`/orders/${order.id}/checkout`, { method: 'POST' });
    const paid = await api(`/orders/${order.id}/pay`, { method: 'POST' });
    cart.clear(); renderCart(); await refreshOrders(); notice(`Заказ №${paid.id} оплачен. Спасибо!`, false);
    byId('account').scrollIntoView({ behavior: 'smooth' });
  } catch (error) { notice(error.message); }
});
async function init() {
  try { menu = await api('/pizzas'); renderMenu(); renderCart(); await restoreSession(); }
  catch (error) {
    const message = document.createElement('p');
    message.className = 'error-box';
    message.textContent = `Не удалось загрузить меню: ${error.message}`;
    byId('menu-grid').replaceChildren(message);
  }
}
init();
