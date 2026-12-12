// Вставьте это вместо старого Renderers
const Renderers = {
  // ... слоты, кубик, монетка оставьте как было ...
  
  mines: () => `
    <div class="mines-wrapper">
      <!-- ЛЕВАЯ КОЛОНКА (Настройки) -->
      <div class="mines-sidebar">
        <div class="mines-mode-switch">
          <button class="active" id="m-mode-manual">Ручная</button>
          <button id="m-mode-auto">Авто</button>
        </div>

        <div>
          <div class="mines-label">Сумма ставки</div>
          <div class="mines-bet-box">
            <span style="color:var(--gold); font-size:16px;">★</span>
            <input type="number" id="m-bet" value="10" min="10">
            <button class="bet-btn" onclick="document.getElementById('m-bet').value = Math.floor(document.getElementById('m-bet').value/2)">½</button>
            <button class="bet-btn" onclick="document.getElementById('m-bet').value *= 2">2x</button>
          </div>
        </div>

        <div class="mines-settings-row">
          <div class="mines-setting">
            <div class="mines-label">Мины</div>
            <div class="mines-counter">
              <button onclick="changeMines(-1)">-</button>
              <span id="m-mines-val">3</span>
              <button onclick="changeMines(1)">+</button>
            </div>
          </div>
          <div class="mines-setting">
            <div class="mines-label">Кристаллы</div>
            <div class="mines-crystals-box">
              💎 <span id="m-crystals-val">22</span>
            </div>
          </div>
        </div>

        <div class="mines-quick-mines">
          <button onclick="setMines(1)" id="qm-1">1</button>
          <button onclick="setMines(3)" class="active" id="qm-3">3</button>
          <button onclick="setMines(5)" id="qm-5">5</button>
          <button onclick="setMines(10)" id="qm-10">10</button>
          <button onclick="setMines(24)" id="qm-24">24</button>
        </div>

        <button class="mines-start-btn" id="m-action-btn" onclick="minesStart()">Начать игру</button>
      </div>

      <!-- ЦЕНТР (Игровое поле 5x5) -->
      <div class="mines-board" id="m-grid">
        ${Array(25).fill(0).map((_, i) => `<div class="mine-cell" id="cell-${i}" onclick="minesOpen(${i})"></div>`).join('')}
      </div>

      <!-- ПРАВАЯ КОЛОНКА (Множители) -->
      <div class="mines-multipliers" id="m-multipliers"></div>
    </div>
    <div id="m-result" class="result-banner" style="display:none; max-width: 800px; margin: 20px auto 0;"></div>
  `
};

// Логика переключения количества мин
let currentMines = 3;

window.changeMines = function(delta) {
  let val = currentMines + delta;
  if (val < 1) val = 1;
  if (val > 24) val = 24;
  setMines(val);
};

window.setMines = function(val) {
  currentMines = val;
  document.getElementById('m-mines-val').textContent = val;
  document.getElementById('m-crystals-val').textContent = 25 - val;
  
  // Подсветка кнопок
  document.querySelectorAll('.mines-quick-mines button').forEach(b => b.classList.remove('active'));
  const btn = document.getElementById('qm-' + val);
  if (btn) btn.classList.add('active');
  
  updateMinesMultipliers();
};

function updateMinesMultipliers() {
  const mines = currentMines;
  const safe = 25 - mines;
  let mults = [];
  let current = 1.0;
  
  for(let i=1; i<=safe; i++) {
    current *= (25 - (i-1)) / (safe - (i-1));
    mults.push({ steps: i, mult: (current * 0.97).toFixed(2) });
  }
  
  // Отрисовка (сверху вниз от максимального к минимальному)
  const container = document.getElementById('m-multipliers');
  container.innerHTML = mults.reverse().map(m => `
    <div class="mult-row ${m.steps === minesState.opened.length ? 'active' : ''}">
      <span>${m.steps} шаг</span>
      <span>x${m.mult}</span>
    </div>
  `).join('');
}

// Функция старта (вызывается из app.js)
window.minesStart = async function() {
  const bet = parseInt(document.getElementById('m-bet').value);
  const mines = currentMines;
  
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
  updateMinesMultipliers(); // Сброс выделения
};

// Открытие клетки
window.minesOpen = async function(cellIdx) {
  if (!minesState.active || minesState.opened.includes(cellIdx)) return;
  
  const res = await api("/mines", { action: "open", id: minesState.id, cell: cellIdx });
  
  if (res.boom) {
    document.getElementById('cell-' + cellIdx).classList.add('boom');
    document.getElementById('cell-' + cellIdx).textContent = '💣';
    minesState.active = false;
    
    // Показываем все мины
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

// Забрать выигрыш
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
