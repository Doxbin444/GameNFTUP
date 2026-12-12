const tg = window.Telegram.WebApp;
tg.ready(); tg.expand();

const API = location.origin + "/api";
let IS_ADMIN = false;

// Каталог игр
const GAMES_CATALOG = [
  { id: "slots", emoji: "🎰", name: "Слоты" },
  { id: "dice", emoji: "🎲", name: "Кубик" },
  { id: "coin", emoji: "🪙", name: "Монетка" },
  { id: "mines", emoji: "💣", name: "Мины" }
];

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

async function refreshBalance() {
  const res = await api("/balance", {});
  if (res.balance !== undefined) document.getElementById("balance").textContent = res.balance;
}

// Навигация по вкладкам
document.querySelectorAll('.nav-btn').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('.nav-btn').forEach(b => b.classList.remove('active'));
    document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
    btn.classList.add('active');
    document.getElementById('tab-' + btn.dataset.tab).classList.add('active');
  };
});

function renderGames() {
  const grid = document.getElementById("games-grid");
  if (!grid) return;
  grid.innerHTML = GAMES_CATALOG.map(g => `
    <div class="game-item" onclick="openGame('${g.id}', '${g.name}')">
      <div class="emoji">${g.emoji}</div>
      <div class="title">${g.name}</div>
    </div>
  `).join('');
}

// Отрисовка игрового процесса
const Renderers = {
  slots: () => `
    <div class="reels" id="reels">
      <div class="reel" id="r0">🍒</div><div class="reel" id="r1">🍋</div><div class="reel" id="r2">🍇</div>
    </div>
    <div class="bet-controls">
      <div class="bet-row">
        <button class="chip active" data-bet="50">50 ★</button>
        <button class="chip" data-bet="100">100 ★</button>
        <button class="chip" data-bet="500">500 ★</button>
      </div>
      <button class="play-btn" onclick="playGame('slots', document.querySelector('#game-body .chip.active').dataset.bet)">Играть</button>
    </div>
    <div id="result"></div>`,
  dice: () => `
    <div style="font-size:96px; text-align:center; margin:40px 0;" id="dice">⚀</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('dice', document.querySelector('#game-body .chip.active').dataset.bet)">Бросить</button>
    </div>
    <div id="result"></div>`,
  coin: () => `
    <div style="font-size:88px; text-align:center; margin:40px 0;" id="coin">🪙</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('coin', document.querySelector('#game-body .chip.active').dataset.bet)">Крутить</button>
    </div>
    <div id="result"></div>`
};

window.openGame = function(id, title) {
  document.getElementById("game-title").textContent = title;
  const body = document.getElementById("game-body");
  if (Renderers[id]) {
    body.innerHTML = Renderers[id]();
    document.querySelectorAll('#game-body .chip').forEach(c => {
      c.onclick = () => {
        document.querySelectorAll('#game-body .chip').forEach(x => x.classList.remove('active'));
        c.classList.add('active');
      };
    });
  } else {
    body.innerHTML = "<div class='empty-state'>В разработке...</div>";
  }
  document.getElementById("game-screen").classList.add("active");
};

window.closeGame = function() {
  document.getElementById("game-screen").classList.remove("active");
  refreshBalance();
};

window.playGame = async function(game, bet) {
  bet = parseInt(bet);
  const res = await api("/play", { game, bet, params: {} });
  if (res.error) return showToast(res.error);
  
  const resultDiv = document.getElementById("result");
  resultDiv.innerHTML = `<div class="result-banner ${res.win ? 'win' : 'lose'}">${res.win ? '+' + res.payout + ' ★' : 'Проигрыш'}</div>`;
  
  if (game === 'slots') {
    const reels = [document.getElementById("r0"), document.getElementById("r1"), document.getElementById("r2")];
    reels.forEach(r => r.textContent = "...");
    setTimeout(() => {
      res.detail.reels.forEach((s, i) => reels[i].textContent = s);
    }, 500);
  } else if (game === 'dice') {
    const faces = ["⚀","⚁","⚂","⚃","⚄","⚅"];
    const el = document.getElementById("dice");
    el.textContent = "...";
    setTimeout(() => el.textContent = faces[res.detail.roll - 1], 500);
  } else if (game === 'coin') {
    const el = document.getElementById("coin");
    el.textContent = "...";
    setTimeout(() => el.textContent = res.detail.side === "heads" ? "🦅" : "🌿", 500);
  }
  refreshBalance();
};

// Профиль
window.openProfile = async function() {
  document.getElementById("profile-screen").classList.add("active");
  
  const me = await api("/me", {});
  const res = await api("/balance", {});
  
  if (me.id) document.getElementById("profile-id").textContent = "ID: " + me.id;
  if (res.balance !== undefined) document.getElementById("profile-balance").textContent = res.balance + " ★";
};

window.closeProfile = function() {
  document.getElementById("profile-screen").classList.remove("active");
};

// Админка
window.openAdmin = function() {
  if (!IS_ADMIN) return;
  document.getElementById("admin-screen").classList.add("active");
};
window.closeAdmin = function() {
  document.getElementById("admin-screen").classList.remove("active");
};
window.adminGive = async function() {
  const uid = document.getElementById("adm-uid").value;
  const amount = document.getElementById("adm-sum").value;
  const r = await api("/admin/give", { user_id: uid, amount });
  if (r.ok) showToast(`Выдано ${amount} ★`);
};

// Инициализация
window.onload = async () => {
  renderGames();
  refreshBalance();
  const me = await api("/me", {});
  if (me.is_admin) IS_ADMIN = true;
  
  // Красивая заглушка для аватарки (SVG иконка профиля)
  const defaultPhoto = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23ffffff'%3E%3Cpath d='M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z'/%3E%3C/svg%3E";
  
  if (tg.initDataUnsafe && tg.initDataUnsafe.user) {
    const photo = tg.initDataUnsafe.user.photo_url || defaultPhoto;
    document.getElementById("header-avatar").src = photo;
    document.getElementById("profile-avatar").src = photo;
    document.getElementById("profile-name").textContent = tg.initDataUnsafe.user.first_name;
  } else {
    document.getElementById("header-avatar").src = defaultPhoto;
    document.getElementById("profile-avatar").src = defaultPhoto;
  }
};
