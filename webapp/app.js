const tg = window.Telegram.WebApp;
tg.ready(); 

// ВКЛЮЧАЕМ ПОЛНОЭКРАННЫЙ РЕЖИМ (как в RubUp)
if (tg.requestFullscreen) {
  tg.requestFullscreen();
} else {
  tg.expand(); // Для старых версий
}

// Блокируем свайп закрытия (опционально, если нужно)
if (tg.disableVerticalSwipes) tg.disableVerticalSwipes();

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

window.toggleDropdown = function() {
  const d = document.getElementById("profile-dropdown");
  d.classList.toggle("active");
};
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

// ИГРОВЫЕ РЕНДЕРЕРЫ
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
    </div><div id="result"></div>`,
  mines: () => `
    <div class="mines-container">
      <div class="mines-sidebar">
        <div class="mines-control-row">
          <button class="mines-btn active">Ручная</button>
          <button class="mines-btn">Авто</button>
        </div>
        
        <div>
          <p style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Сумма ставки</p>
          <div class="mines-input-group">
            <span style="padding:0 10px;">★</span>
            <input type="number" id="m-bet" value="10" min="10">
            <button onclick="document.getElementById('m-bet').value = Math.floor(document.getElementById('m-bet').value/2)">½</button>
            <button onclick="document.getElementById('m-bet').value *= 2">2x</button>
          </div>
        </div>

        <div style="display:flex; gap:10px;">
          <div style="flex:1;">
            <p style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Мины</p>
            <div class="mines-input-group">
              <button onclick="changeMines(-1)">-</button>
              <input type="number" id="m-mines" value="3" min="1" max="24" readonly>
              <button onclick="changeMines(1)">+</button>
            </div>
          </div>
          <div style="flex:1;">
            <p style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Кристаллы</p>
            <div class="mines-input-group" style="background:transparent; padding:0;">
              <div style="background:#1f2333; width:100%; padding:12px; border-radius:12px; text-align:center; font-weight:800; font-size:18px;">
                💎 <span id="m-crystals">22</span>
              </div>
            </div>
          </div>
        </div>

        <div class="mines-quick-btns">
          <button onclick="setMines(1)">1</button>
          <button onclick="setMines(3)">3</button>
          <button onclick="setMines(5)">5</button>
          <button onclick="setMines(10)">10</button>
          <button onclick="setMines(24)">24</button>
        </div>

        <button class="play-btn" id="m-action-btn" style="margin-top:10px;" onclick="minesStart()">Начать игру</button>
        
        <div class="mines-multipliers" id="m-multipliers"></div>
      </div>

      <div class="mines-main">
        <div class="mines-grid" id="m-grid">
          ${Array(25).fill(0).map((_, i) => `<div class="mine-cell" id="cell-${i}" onclick="minesOpen(${i})"></div>`).join('')}
        </div>
        <div id="m-result" class="result-banner" style="display:none;"></div>
      </div>
    </div>
  `
};

window.openGame = function(id, title) {
  document.getElementById("game-title").textContent = title;
  const body = document.getElementById("game-body");
  if (Renderers[id]) {
    body.innerHTML = Renderers[id]();
    if (id === 'slots' || id === 'dice' || id === 'coin') {
      document.querySelectorAll('#game-body .chip').forEach(c => {
        c.onclick = () => {
          document.querySelectorAll('#game-body .chip').forEach(x => x.classList.remove('active'));
          c.classList.add('active');
        };
      });
    }
    if (id === 'mines') {
      setTimeout(updateMinesMultipliers, 50);
    }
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

// MINES LOGIC
let minesState = { id: null, active: false, mines: 3, opened: [] };

window.changeMines = function(delta) {
  const inp = document.getElementById('m-mines');
  let val = parseInt(inp.value) + delta;
  if (val < 1) val = 1;
  if (val > 24) val = 24;
  inp.value = val;
  document.getElementById('m-crystals').textContent = 25 - val;
  updateMinesMultipliers();
};

window.setMines = function(val) {
  document.getElementById('m-mines').value = val;
  document.getElementById('m-crystals').textContent = 25 - val;
  updateMinesMultipliers();
};

function updateMinesMultipliers() {
  const mines = parseInt(document.getElementById('m-mines').value);
  const safe = 25 - mines;
  let mults = [];
  let current = 1.0;
  for(let i=1; i<=safe; i++) {
    current *= (25 - (i-1)) / (safe - (i-1));
    mults.push({ steps: i, mult: (current * 0.97).toFixed(2) });
  }
  
  const container = document.getElementById('m-multipliers');
  container.innerHTML = mults.reverse().map(m => `
    <div class="mult-row ${m.steps === minesState.opened.length ? 'active' : ''}">
      <span>Шаг ${m.steps}</span>
      <span>x${m.mult}</span>
    </div>
  `).join('');
}

window.minesStart = async function() {
  const bet = parseInt(document.getElementById('m-bet').value);
  const mines = parseInt(document.getElementById('m-mines').value);
  
  const res = await api("/mines", { action: "start", bet, mines });
  if (res.error) return showToast("Ошибка: " + res.error);
  
  minesState.id = res.id;
  minesState.active = true;
  minesState.mines = mines;
  minesState.opened = [];
  
  document.querySelectorAll('.mine-cell').forEach(c => {
    c.className = 'mine-cell';
    c.textContent = '';
  });
  document.getElementById('m-result').style.display = 'none';
  document.getElementById('m-action-btn').textContent = 'Забрать';
  document.getElementById('m-action-btn').onclick = minesCashout;
  document.getElementById('m-action-btn').style.background = '#22c55e';
  
  refreshBalance();
};

window.minesOpen = async function(cellIdx) {
  if (!minesState.active) return;
  if (minesState.opened.includes(cellIdx)) return;
  
  const res = await api("/mines", { action: "open", id: minesState.id, cell: cellIdx });
  
  if (res.boom) {
    document.getElementById('cell-' + cellIdx).classList.add('boom');
    document.getElementById('cell-' + cellIdx).textContent = '💣';
    minesState.active = false;
    
    res.field.forEach(m => {
      const el = document.getElementById('cell-' + m);
      el.classList.add('boom');
      el.textContent = '💣';
    });
    
    document.getElementById('m-result').style.display = 'block';
    document.getElementById('m-result').className = 'result-banner lose';
    document.getElementById('m-result').textContent = 'Вы взорвались!';
    
    document.getElementById('m-action-btn').textContent = 'Начать игру';
    document.getElementById('m-action-btn').onclick = minesStart;
    document.getElementById('m-action-btn').style.background = 'var(--primary)';
    refreshBalance();
    return;
  }
  
  minesState.opened = res.opened;
  document.getElementById('cell-' + cellIdx).classList.add('safe');
  document.getElementById('cell-' + cellIdx).textContent = '💎';
  updateMinesMultipliers();
};

window.minesCashout = async function() {
  if (!minesState.active || minesState.opened.length === 0) return;
  
  const res = await api("/mines", { action: "cashout", id: minesState.id });
  if (res.error) return showToast(res.error);
  
  minesState.active = false;
  document.getElementById('m-result').style.display = 'block';
  document.getElementById('m-result').className = 'result-banner win';
  document.getElementById('m-result').textContent = `Выигрыш: +${res.payout} ★ (x${res.mult})`;
  
  document.getElementById('m-action-btn').textContent = 'Начать игру';
  document.getElementById('m-action-btn').onclick = minesStart;
  document.getElementById('m-action-btn').style.background = 'var(--primary)';
  
  refreshBalance();
};

// SCREENS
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
  
  if (tg.initDataUnsafe && tg.initDataUnsafe.user) {
    const u = tg.initDataUnsafe.user;
    const photo = u.photo_url || DEFAULT_AVATAR;
    document.getElementById("header-avatar").src = photo;
    document.getElementById("dropdown-avatar").src = photo;
    document.getElementById("dropdown-name").textContent = u.first_name;
    document.getElementById("ref-link").value = `https://t.me/NFTUPGame_bot?start=ref_${u.id}`;
  }
};
