const tg = window.Telegram.WebApp;
tg.ready(); tg.expand(); 

const API = location.origin + "/api";
const DEFAULT_AVATAR = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23ffffff'%3E%3Cpath d='M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z'/%3E%3C/svg%3E";
const GAMES_CATALOG = [
  { id: "slots", emoji: "🎰", name: "Слоты" },
  { id: "dice", emoji: "🎲", name: "Кубик" },
  { id: "coin", emoji: "🪙", name: "Монетка" }
];

let IS_ADMIN = false;

async function api(path, body) {
  try {
    const r = await fetch(API + path, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Telegram-Init-Data": tg.initData || "" },
      body: JSON.stringify(body || {})
    });
    return await r.json();
  } catch (e) { return {}; }
}

function showToast(text) {
  const t = document.getElementById("toast");
  t.textContent = text; t.classList.add("show");
  clearTimeout(window.__toastT);
  window.__toastT = setTimeout(() => t.classList.remove("show"), 2500);
}

window.toggleDropdown = () => document.getElementById("profile-dropdown").classList.toggle("active");

async function refreshBalance() {
  const res = await api("/balance", {});
  if (res.balance !== undefined) {
    document.getElementById("balance").textContent = res.balance;
    document.getElementById("dropdown-balance").textContent = res.balance;
  }
}

function renderGames() {
  const grid = document.getElementById("games-grid");
  grid.innerHTML = GAMES_CATALOG.map(g => `
    <div class="game-item" onclick="openGame('${g.id}', '${g.name}')">
      <div class="emoji">${g.emoji}</div>
      <div class="title">${g.name}</div>
    </div>
  `).join('');
}

window.openAdmin = function() {
  if (!IS_ADMIN) return;
  document.getElementById("profile-dropdown").classList.remove("active");
  document.getElementById("screen-admin").classList.add("active");
};

window.adminGive = async function() {
  const id = document.getElementById("adm-target").value;
  const amount = document.getElementById("adm-amount").value;
  if (!id || !amount) return showToast("Заполните поля");
  
  const res = await api("/give", { target_id: parseInt(id), amount: parseInt(amount) });
  if (res.ok) {
    showToast(`✅ Выдано ${amount} ★ (ID: ${id})`);
    document.getElementById("adm-target").value = "";
    document.getElementById("adm-amount").value = "";
  } else showToast("Ошибка доступа");
};

window.adminBan = async function(isBan) {
  const id = document.getElementById("adm-ban-id").value;
  if (!id) return showToast("Введите ID");
  
  const res = await api("/ban", { target_id: parseInt(id), ban: isBan });
  if (res.ok) {
    showToast(isBan ? `🚫 Игрок ${id} забанен` : `✅ Игрок ${id} разбанен`);
    document.getElementById("adm-ban-id").value = "";
  } else showToast("Ошибка доступа");
};

const Renderers = {
  slots: () => `
    <div class="reels" id="reels"><div class="reel">🍒</div><div class="reel">🍋</div><div class="reel">🍇</div></div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button><button class="chip" data-bet="100">100 ★</button></div>
      <button class="play-btn" onclick="playGame('slots', document.querySelector('.chip.active').dataset.bet)">Играть</button>
    </div><div id="result"></div>`,
  dice: () => `
    <div style="font-size:96px; text-align:center; margin:40px 0;" id="dice">⚀</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('dice', document.querySelector('.chip.active').dataset.bet)">Бросить</button>
    </div><div id="result"></div>`,
  coin: () => `
    <div style="font-size:88px; text-align:center; margin:40px 0;" id="coin">🪙</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('coin', document.querySelector('.chip.active').dataset.bet)">Крутить</button>
    </div><div id="result"></div>`
};

window.openGame = function(id, title) {
  document.getElementById("game-title").textContent = title;
  const body = document.getElementById("game-body");
  body.innerHTML = Renderers[id]();
  document.querySelectorAll('#game-body .chip').forEach(c => {
    c.onclick = () => { document.querySelectorAll('#game-body .chip').forEach(x => x.classList.remove('active')); c.classList.add('active'); };
  });
  document.getElementById("screen-game").classList.add("active");
};

window.playGame = async function(game, bet) {
  const res = await api("/play", { game, bet: parseInt(bet) });
  if (res.error === "no_funds") return showToast("Недостаточно звезд");
  if (res.error === "banned") return showToast("Вы забанены");
  
  document.getElementById("result").innerHTML = `<div class="result-banner ${res.win ? 'win' : 'lose'}">${res.win ? '+' + res.payout + ' ★' : 'Проигрыш'}</div>`;
  refreshBalance();
};

window.openWallet = function() { 
  document.getElementById("profile-dropdown").classList.remove("active");
  document.getElementById("screen-wallet").classList.add("active"); 
};

window.openProfile = () => { document.getElementById("profile-dropdown").classList.remove("active"); document.getElementById("screen-profile").classList.add("active"); };
window.closeScreen = (id) => { document.getElementById(id).classList.remove("active"); refreshBalance(); };

window.onload = async () => {
  renderGames();
  refreshBalance();
  
  const me = await api("/me", {});
  if (me.is_admin) {
    IS_ADMIN = true;
    document.getElementById("admin-tab").style.display = "block";
  }
  
  if (tg.initDataUnsafe && tg.initDataUnsafe.user) {
    const photo = tg.initDataUnsafe.user.photo_url || DEFAULT_AVATAR;
    document.getElementById("header-avatar").src = photo;
    document.getElementById("dropdown-avatar").src = photo;
    document.getElementById("dropdown-name").textContent = tg.initDataUnsafe.user.first_name;
    document.getElementById("profile-name").textContent = tg.initDataUnsafe.user.first_name;
    document.getElementById("profile-avatar").src = photo;
  }
};
