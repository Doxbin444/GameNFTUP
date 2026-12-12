// ================== БАЗОВЫЕ ФУНКЦИИ ==================
const tg = window.Telegram.WebApp;
tg.ready();
tg.expand();

const API = location.origin + "/api";

async function api(path, body) {
  try {
    const r = await fetch(API + path, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Telegram-Init-Data": tg.initData || ""
      },
      body: JSON.stringify(body || {})
    });
    return await r.json();
  } catch (e) {
    console.error(e);
    return {};
  }
}

function showToast(text) {
  const t = document.getElementById("toast");
  if (!t) return;
  t.textContent = text;
  t.classList.add("show");
  clearTimeout(window.__toastT);
  window.__toastT = setTimeout(() => t.classList.remove("show"), 2500);
}

async function refreshBalance() {
  const res = await api("/balance", {});
  if (res.balance !== undefined) {
    document.getElementById("balance").textContent = "💰 " + res.balance;
  }
}

// ================== ИГРЫ И UI ==================
const Renderers = {
  slots: () => ({
    html: `
      <div class="reels">
        <div class="reel" id="r0">🍒</div>
        <div class="reel" id="r1">🍋</div>
        <div class="reel" id="r2">🍇</div>
      </div>
      <div class="bet-controls">
        <div class="bet-row">
          <button class="chip active" data-bet="50">50 💵</button>
          <button class="chip" data-bet="100">100 💵</button>
          <button class="chip" data-bet="500">500 💵</button>
        </div>
        <button class="play-btn">🎰 Играть</button>
      </div>
      <div id="result"></div>`,
    bind: (root, api) => {
      let bet = 50;
      root.querySelectorAll(".chip").forEach(b => {
        b.onclick = () => {
          root.querySelectorAll(".chip").forEach(x => x.classList.remove("active"));
          b.classList.add("active"); bet = +b.dataset.bet;
        };
      });
      root.querySelector(".play-btn").onclick = async () => {
        const r = await api.play("slots", bet, {});
        if (r.error) return showToast(r.error);
        const reels = [0,1,2].map(i => document.getElementById("r"+i));
        reels.forEach(el => el.classList.add("spin"));
        await new Promise(res => setTimeout(res, 800));
        reels.forEach(el => el.classList.remove("spin"));
        r.detail.reels.forEach((s,i) => reels[i].textContent = s);
        document.getElementById("result").innerHTML = 
          `<div class="result-banner ${r.win?'win':'lose'}">${r.win?'Выигрыш: '+r.payout:'Проигрыш'}</div>`;
        refreshBalance();
      };
    }
  }),
  dice: () => ({
    html: `
      <div class="dice-face" id="dice">⚀</div>
      <div class="bet-controls">
        <div class="bet-row">
          <button class="chip active" data-bet="50">50 💵</button>
          <button class="chip" data-bet="100">100 💵</button>
        </div>
        <button class="play-btn">🎲 Бросить</button>
      </div>
      <div id="result"></div>`,
    bind: (root, api) => {
      let bet = 50;
      root.querySelectorAll(".chip").forEach(b => {
        b.onclick = () => {
          root.querySelectorAll(".chip").forEach(x => x.classList.remove("active"));
          b.classList.add("active"); bet = +b.dataset.bet;
        };
      });
      root.querySelector(".play-btn").onclick = async () => {
        const r = await api.play("dice", bet, {});
        if (r.error) return showToast(r.error);
        const el = document.getElementById("dice");
        const faces = ["⚀","⚁","⚂","⚃","⚄","⚅"];
        el.classList.add("roll");
        await new Promise(res => setTimeout(res, 400));
        el.classList.remove("roll");
        el.textContent = faces[r.detail.roll - 1];
        document.getElementById("result").innerHTML = 
          `<div class="result-banner ${r.win?'win':'lose'}">${r.win?'Выигрыш: '+r.payout:'Проигрыш'}</div>`;
        refreshBalance();
      };
    }
  }),
  coin: () => ({
    html: `
      <div class="coin-face" id="coin">🪙</div>
      <div class="bet-controls">
        <div class="bet-row">
          <button class="chip active" data-bet="50">50 💵</button>
        </div>
        <button class="play-btn">🪙 Крутить</button>
      </div>
      <div id="result"></div>`,
    bind: (root, api) => {
      let bet = 50;
      root.querySelector(".play-btn").onclick = async () => {
        const r = await api.play("coin", bet, { choice: "heads" });
        if (r.error) return showToast(r.error);
        const el = document.getElementById("coin");
        el.classList.add("flip");
        await new Promise(res => setTimeout(res, 500));
        el.classList.remove("flip");
        el.textContent = r.detail.side === "heads" ? "🦅" : "🌿";
        document.getElementById("result").innerHTML = 
          `<div class="result-banner ${r.win?'win':'lose'}">${r.win?'Выигрыш: '+r.payout:'Проигрыш'}</div>`;
        refreshBalance();
      };
    }
  })
};

// Заглушки для остальных игр
["mines", "roulette", "crash", "wheel"].forEach(g => {
  Renderers[g] = () => ({
    html: `<p style="text-align:center; color:#888; padding: 20px 0;">Игра в разработке...</p>`
  });
});

// ================== НАВИГАЦИЯ ==================
function backToCatalog() {
  document.querySelectorAll(".screen").forEach(x => x.classList.remove("active"));
  document.getElementById("catalog").classList.add("active");
  if (typeof IS_ADMIN !== "undefined" && IS_ADMIN) {
    document.getElementById("admin-btn").style.display = "block";
  }
}

function openGame(g) {
  document.querySelectorAll(".screen").forEach(x => x.classList.remove("active"));
  document.getElementById("game-screen").classList.add("active");
  document.getElementById("game-title").textContent = g.name;
  document.getElementById("admin-btn").style.display = "none";

  const body = document.getElementById("game-body");
  const renderer = Renderers[g.id]();
  body.innerHTML = renderer.html;

  const apiObj = {
    play: async (game, bet, params) => {
      return await api("/play", { game, bet, params });
    }
  };
  if (renderer.bind) renderer.bind(body, apiObj);
}

// ================== АДМИНКА ==================
let IS_ADMIN = false;

async function initAdmin() {
  const me = await api("/me", {});
  IS_ADMIN = me.is_admin === true;
  if (IS_ADMIN) {
    document.getElementById("admin-btn").style.display = "block";
  }
}

function openAdmin() {
  if (!IS_ADMIN) return;
  document.querySelectorAll(".screen").forEach(x => x.classList.remove("active"));
  document.getElementById("admin-screen").classList.add("active");
  document.getElementById("admin-btn").style.display = "none";
}

async function adminGive() {
  const uid = +document.getElementById("adm-uid").value;
  const amount = +document.getElementById("adm-sum").value;
  const reason = document.getElementById("adm-reason").value || null;
  if (!uid || !amount) { showToast("Заполните ID и сумму"); return; }
  const r = await api("/admin/give", { user_id: uid, amount, reason });
  if (r.ok) {
    showToast(`Выдано ${amount} → ${uid}. Баланс: ${r.balance}`);
    document.getElementById("adm-sum").value = "";
    document.getElementById("adm-reason").value = "";
  } else {
    showToast("Ошибка: " + (r.error || "unknown"));
  }
}

async function adminFind() {
  const q = document.getElementById("adm-find").value.trim();
  if (!q) return;
  const r = await api("/admin/find", { query: q });
  const box = document.getElementById("adm-find-result");
  if (!r.items?.length) { box.innerHTML = "<p style='color:#888'>Не найдено</p>"; return; }
  box.innerHTML = r.items.map(x => `
    <div class="history-item">
      <span><code>${x.id}</code> @${x.username || "—"}</span>
      <span class="win">${x.balance} 💵</span>
    </div>`).join("");
}

async function adminLog() {
  const r = await api("/admin/log", {});
  const box = document.getElementById("adm-log");
  if (!r.items?.length) { box.innerHTML = "<p style='color:#888'>Журнал пуст</p>"; return; }
  box.innerHTML = r.items.map(x => `
    <div class="history-item">
      <span>${x.admin} → ${x.target}${x.reason ? " · " + x.reason : ""}</span>
      <span class="${x.delta >= 0 ? "win" : "lose"}">
        ${x.delta >= 0 ? "+" : ""}${x.delta} 💵
      </span>
    </div>`).join("");
}

// ================== ИНИЦИАЛИЗАЦИЯ ==================
window.onload = () => {
  renderCatalog(openGame);
  refreshBalance();
  initAdmin();
};