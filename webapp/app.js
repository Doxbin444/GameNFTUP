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

// Управление выпадающим меню
window.toggleDropdown = function() {
  const d = document.getElementById("profile-dropdown");
  d.classList.toggle("active");
};
// Закрыть меню при клике вне его
document.addEventListener('click', function(event) {
  const d = document.getElementById("profile-dropdown");
  if (d && d.classList.contains("active") && !event.target.closest('.avatar-container')) {
    d.classList.remove("active");
  }
});

async function refreshBalance() {
  const res = await api("/balance", {});
  if (res.balance !== undefined) {
    document.getElementById("balance").textContent = res.balance;
    document.getElementById("profile-balance").textContent = res.balance;
    document.getElementById("dropdown-balance").textContent = res.balance;
  }
}

// Навигация
document.querySelectorAll('.header-center .nav-btn').forEach(btn => {
  btn.onclick = () => {
    document.querySelectorAll('.header-center .nav-btn').forEach(b => b.classList.remove('active'));
    btn.classList.add('active');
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

window.openProfile = async function() { 
  document.getElementById("profile-dropdown").classList.remove("active");
  document.getElementById("screen-profile").classList.add("active"); 
  const data = await api("/profile", {}); 
  
  document.getElementById("profile-name").textContent = data.name;
  document.getElementById("profile-username").textContent = "ID: " + data.id;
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

window.goToTelegramProfile = function(username) {
  if (!username) { showToast("У этого игрока нет @username"); return; }
  tg.openTelegramLink(`https://t.me/${username}`);
};

window.openFriends = async function() { 
  document.getElementById("profile-dropdown").classList.remove("active");
  document.getElementById("screen-friends").classList.add("active"); 
  const data = await api("/friends", {});
  
  document.getElementById("friends-list").innerHTML = data.friends.length ? data.friends.map(f => `
    <div class="friend-item" style="cursor:pointer;" onclick="goToTelegramProfile('${f.username}')">
      <img src="${f.photo || DEFAULT_AVATAR}" style="width: 40px; height: 40px; border-radius: 50%; object-fit: cover; background: #2a2e45;">
      <div>
        <p style="font-weight:700;">${f.name}</p>
        ${f.username ? `<p style="color:var(--text-muted); font-size:12px;">@${f.username}</p>` : ''}
      </div>
    </div>
  `).join('') : '<div style="color:var(--text-muted); font-size:12px;">Нет друзей</div>';
};

window.openWallet = function() { 
  document.getElementById("profile-dropdown").classList.remove("active");
  document.getElementById("screen-wallet").classList.add("active"); 
};
window.closeScreen = function(id) { document.getElementById(id).classList.remove("active"); refreshBalance(); };

window.copyRef = function() {
  const link = document.getElementById("ref-link");
  link.select(); document.execCommand("copy");
  showToast("Ссылка скопирована!");
};

window.onload = async () => {
  renderGames();
  refreshBalance();
  
  const me = await api("/me", {});
  
  if (tg.initDataUnsafe && tg.initDataUnsafe.user) {
    const u = tg.initDataUnsafe.user;
    const photo = u.photo_url || DEFAULT_AVATAR;
    document.getElementById("header-avatar").src = photo;
    document.getElementById("dropdown-avatar").src = photo;
    document.getElementById("dropdown-name").textContent = u.first_name;
    document.getElementById("ref-link").value = `https://t.me/NFTUPGame_bot?start=ref_${u.id}`;
  }
};
