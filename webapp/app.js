const tg = window.Telegram.WebApp;
tg.ready(); tg.expand();

const API = location.origin + "/api";
const DEFAULT_AVATAR = "data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%23ffffff'%3E%3Cpath d='M12 12c2.21 0 4-1.79 4-4s-1.79-4-4-4-4 1.79-4 4 1.79 4 4 4zm0 2c-2.67 0-8 1.34-8 4v2h16v-2c0-2.66-5.33-4-8-4z'/%3E%3C/svg%3E";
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
  if (res.balance !== undefined) {
    document.getElementById("balance").textContent = res.balance;
  }
}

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

const Renderers = {
  slots: () => `
    <div class="reels" id="reels">
      <div class="reel" id="r0">🍒</div><div class="reel" id="r1">🍋</div><div class="reel" id="r2">🍇</div>
    </div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button><button class="chip" data-bet="100">100 ★</button></div>
      <button class="play-btn" onclick="playGame('slots', document.querySelector('#game-body .chip.active').dataset.bet)">Играть</button>
    </div><div id="result"></div>`,
  dice: () => `
    <div style="font-size:96px; text-align:center; margin:40px 0;" id="dice">⚀</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('dice', document.querySelector('#game-body .chip.active').dataset.bet)">Бросить</button>
    </div><div id="result"></div>`,
  coin: () => `
    <div style="font-size:88px; text-align:center; margin:40px 0;" id="coin">🪙</div>
    <div class="bet-controls">
      <div class="bet-row"><button class="chip active" data-bet="50">50 ★</button></div>
      <button class="play-btn" onclick="playGame('coin', document.querySelector('#game-body .chip.active').dataset.bet)">Крутить</button>
    </div><div id="result"></div>`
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
  } else { body.innerHTML = "<div class='empty-state'>В разработке...</div>"; }
  document.getElementById("screen-game").classList.add("active");
};

window.playGame = async function(game, bet) {
  const res = await api("/play", { game, bet: parseInt(bet), params: {} });
  if (res.error) return showToast(res.error);
  document.getElementById("result").innerHTML = `<div class="result-banner ${res.win ? 'win' : 'lose'}">${res.win ? '+' + res.payout + ' ★' : 'Проигрыш'}</div>`;
  if (res.gift) showToast(`🎁 Выпал НФТ: ${res.gift.name}!`);
  
  if (game === 'slots') {
    const reels = [document.getElementById("r0"), document.getElementById("r1"), document.getElementById("r2")];
    reels.forEach(r => r.textContent = "...");
    setTimeout(() => { res.detail.reels.forEach((s, i) => reels[i].textContent = s); }, 500);
  } else if (game === 'dice') {
    const el = document.getElementById("dice"); el.textContent = "...";
    setTimeout(() => el.textContent = ["⚀","⚁","⚂","⚃","⚄","⚅"][res.detail.roll - 1], 500);
  } else if (game === 'coin') {
    const el = document.getElementById("coin"); el.textContent = "...";
    setTimeout(() => el.textContent = res.detail.side === "heads" ? "🦅" : "🌿", 500);
  }
  refreshBalance();
};

// Открытие СВОЕГО профиля
window.openProfile = async function() { 
  document.getElementById("screen-profile").classList.add("active"); 
  const data = await api("/profile", {}); // Без target_id вернет свой профиль
  
  document.getElementById("profile-name").textContent = data.name;
  document.getElementById("profile-username").textContent = "ID: " + data.id;
  document.getElementById("profile-balance").textContent = data.balance;
  document.getElementById("profile-avatar").src = data.photo || DEFAULT_AVATAR;
  
  document.getElementById("stat-turnover").textContent = data.stats.total_bet + " ★";
  document.getElementById("stat-games").textContent = data.stats.games;
  document.getElementById("stat-wins").textContent = data.stats.wins;
  document.getElementById("stat-favorite").textContent = data.stats.favorite;
  document.getElementById("profile-friends-count").textContent = data.friends_count;
  
  const invGrid = document.getElementById("inventory-grid");
  invGrid.innerHTML = data.inventory.length ? data.inventory.map(i => `
    <div class="inv-item">🎁<br><span style="font-size:10px; font-weight:800;">${i.price} ★</span></div>
  `).join('') : '<div style="color:var(--text-muted); font-size:12px;">Пусто</div>';
};

// Открытие ЧУЖОГО профиля (друга)
window.openFriendProfile = async function(friendId) {
  document.getElementById("screen-friend-profile").classList.add("active");
  const data = await api("/profile", { target_id: friendId });
  
  document.getElementById("f-name").textContent = data.name;
  document.getElementById("f-id").textContent = "ID: " + data.id;
  document.getElementById("f-balance").textContent = data.balance;
  document.getElementById("f-avatar").src = data.photo || DEFAULT_AVATAR;
  
  document.getElementById("f-stat-turnover").textContent = data.stats.total_bet + " ★";
  document.getElementById("f-stat-games").textContent = data.stats.games;
  document.getElementById("f-stat-wins").textContent = data.stats.wins;
  document.getElementById("f-stat-favorite").textContent = data.stats.favorite;
};

window.openFriends = async function() { 
  document.getElementById("screen-friends").classList.add("active"); 
  const data = await api("/friends", {});
  
  document.getElementById("friends-list").innerHTML = data.friends.length ? data.friends.map(f => `
    <div class="friend-item" style="cursor:pointer;" onclick="openFriendProfile(${f.id})">
      <img src="${f.photo || DEFAULT_AVATAR}" style="width: 40px; height: 40px; border-radius: 50%; object-fit: cover;">
      <div><p style="font-weight:700;">${f.name}</p></div>
    </div>
  `).join('') : '<div style="color:var(--text-muted); font-size:12px;">Нет друзей</div>';
};

window.openWallet = function() { document.getElementById("screen-wallet").classList.add("active"); };
window.closeScreen = function(id) { document.getElementById(id).classList.remove("active"); refreshBalance(); };

window.copyRef = function() {
  const link = document.getElementById("ref-link");
  link.select(); document.execCommand("copy");
  showToast("Ссылка скопирована!");
};

window.onload = async () => {
  renderGames();
  refreshBalance();
  
  if (tg.initDataUnsafe && tg.initDataUnsafe.user) {
    const u = tg.initDataUnsafe.user;
    document.getElementById("header-avatar").src = u.photo_url || DEFAULT_AVATAR;
    document.getElementById("profile-avatar").src = u.photo_url || DEFAULT_AVATAR;
    
    // Генерация реферальной ссылки
    document.getElementById("ref-link").value = `https://t.me/NFTUPGame_bot?start=ref_${u.id}`;
  }
};
