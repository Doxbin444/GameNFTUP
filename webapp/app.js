const tg = window.Telegram.WebApp;
tg.ready(); tg.expand();

async function api(path, body) {
  const r = await fetch(location.origin + "/api" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Telegram-Init-Data": tg.initData || "" },
    body: JSON.stringify(body || {})
  });
  return await r.json();
}

async function updateBalance() {
  const res = await api("/balance", {});
  if (res.balance !== undefined) document.getElementById("balance").textContent = res.balance;
}

// Инициализация при загрузке
tg.onEvent('themeChanged', () => {});
updateBalance();

document.getElementById("play-btn").onclick = async () => {
  const res = await api("/play", { bet: 50 });
  document.getElementById("result").textContent = res.win ? "+100 ★" : "Проигрыш";
  updateBalance();
};
