<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>NFTUP</title>
<script src="https://telegram.org/js/telegram-web-app.js"></script>
<link rel="stylesheet" href="style.css?v=7">
</head>
<body>

  <header>
    <div class="header-left">
      <div class="logo">NFTUP</div>
    </div>
    <div class="header-right">
      <div class="balance-pill"><span class="star">★</span> <span id="balance">0</span></div>
      <button class="btn-deposit" onclick="openWallet()">Пополнить</button>
      <img id="header-avatar" class="avatar" src="" onclick="openProfile()" style="cursor: pointer;">
    </div>
  </header>

  <nav class="main-nav">
    <button class="nav-btn active" data-tab="games">🎮 Игры</button>
    <button class="nav-btn" data-tab="cases">🎁 Кейсы</button>
    <button class="nav-btn" data-tab="tasks">📋 Задания</button>
    <button class="nav-btn" data-tab="bonuses">💎 Бонусы</button>
    <button class="nav-btn" data-tab="vip">👑 VIP</button>
  </nav>

  <main id="content">
    <div id="tab-games" class="tab-content active">
      <div class="hero-banner">
        <div class="hero-text">
          <h1>Подарок</h1>
          <p>за пополнение</p>
          <button class="btn-primary" onclick="openWallet()">Пополнить</button>
        </div>
        <div class="hero-image">🎁</div>
      </div>
      <h2 class="section-title">Игры</h2>
      <div class="games-grid" id="games-grid"></div>
    </div>
    <div id="tab-cases" class="tab-content"><h2 class="section-title">Скоро...</h2></div>
    <div id="tab-tasks" class="tab-content"><h2 class="section-title">Скоро...</h2></div>
    <div id="tab-bonuses" class="tab-content"><h2 class="section-title">Скоро...</h2></div>
    <div id="tab-vip" class="tab-content"><h2 class="section-title">Скоро...</h2></div>
  </main>

  <!-- ЭКРАН: МОЙ ПРОФИЛЬ -->
  <div id="screen-profile" class="screen">
    <div class="game-header">
      <button class="back-btn" onclick="closeScreen('screen-profile')">←</button>
      <h2>Профиль</h2>
    </div>
    <div class="profile-layout">
      <div class="profile-card">
        <div style="display:flex; align-items:center; gap:12px; margin-bottom: 20px;">
          <img id="profile-avatar" class="avatar" style="width: 64px; height: 64px;" src="">
          <div>
            <h2 id="profile-name" style="margin-bottom: 2px;">Игрок</h2>
            <p id="profile-username" style="color: var(--text-muted); font-size: 13px;">@username</p>
          </div>
        </div>
        <div class="balance-block">
          <p style="color: var(--text-muted); font-size: 14px; margin-bottom: 4px;">Баланс</p>
          <div style="font-size: 32px; font-weight: 800; color: var(--text);"><span id="profile-balance">0</span> ★</div>
        </div>
        <div style="display:flex; gap:8px; margin-top:20px;">
          <button class="btn-primary" style="flex:1;" onclick="openWallet()">Пополнить</button>
          <button class="btn-secondary" style="flex:1;">Вывести</button>
        </div>
      </div>

      <div class="profile-card">
        <h3>Моя статистика</h3>
        <div class="stats-grid" style="margin-top:12px;">
          <div class="stat-box"><span>Оборот</span><strong id="stat-turnover">0 ★</strong></div>
          <div class="stat-box"><span>Игр</span><strong id="stat-games">0</strong></div>
          <div class="stat-box"><span>Побед</span><strong id="stat-wins">0</strong></div>
          <div class="stat-box"><span>Любимая</span><strong id="stat-favorite">Нет</strong></div>
        </div>
      </div>

      <div class="profile-card" style="display:flex; justify-content:space-between; align-items:center;">
        <div>
          <h3 style="margin-bottom:4px;">👥 Друзья</h3>
          <p style="color:var(--text-muted); font-size:13px;"><span id="profile-friends-count">0</span> друзей</p>
        </div>
        <button class="btn-primary" onclick="openFriends()">Пригласить</button>
      </div>

      <div class="profile-card">
        <h3 style="margin-bottom: 12px;">Инвентарь (НФТ)</h3>
        <div id="inventory-grid" style="display:flex; gap:12px; flex-wrap:wrap;"></div>
      </div>
    </div>
  </div>

  <!-- ЭКРАН: ПРОФИЛЬ ДРУГА -->
  <div id="screen-friend-profile" class="screen">
    <div class="game-header">
      <button class="back-btn" onclick="closeScreen('screen-friend-profile')">←</button>
      <h2>Профиль друга</h2>
    </div>
    <div class="profile-layout">
      <div class="profile-card">
        <div style="display:flex; align-items:center; gap:12px; margin-bottom: 20px;">
          <img id="f-avatar" class="avatar" style="width: 64px; height: 64px;" src="">
          <div>
            <h2 id="f-name" style="margin-bottom: 2px;">Игрок</h2>
            <p id="f-id" style="color: var(--text-muted); font-size: 13px;">ID: 0</p>
          </div>
        </div>
        <div class="balance-block">
          <p style="color: var(--text-muted); font-size: 14px; margin-bottom: 4px;">Баланс</p>
          <div style="font-size: 32px; font-weight: 800; color: var(--text);"><span id="f-balance">0</span> ★</div>
        </div>
      </div>

      <div class="profile-card">
        <h3>Статистика</h3>
        <div class="stats-grid" style="margin-top:12px;">
          <div class="stat-box"><span>Оборот</span><strong id="f-stat-turnover">0 ★</strong></div>
          <div class="stat-box"><span>Игр</span><strong id="f-stat-games">0</strong></div>
          <div class="stat-box"><span>Побед</span><strong id="f-stat-wins">0</strong></div>
          <div class="stat-box"><span>Любимая</span><strong id="f-stat-favorite">Нет</strong></div>
        </div>
      </div>
    </div>
  </div>

  <!-- ЭКРАН: ДРУЗЬЯ -->
  <div id="screen-friends" class="screen">
    <div class="game-header">
      <button class="back-btn" onclick="closeScreen('screen-friends')">←</button>
      <h2>Друзья</h2>
    </div>
    <div class="profile-layout">
      <div class="profile-card">
        <h3>Моя ссылка</h3>
        <div style="display:flex; gap:8px; margin-top:12px;">
          <input type="text" id="ref-link" readonly style="flex:1; background:var(--bg); border:none; color:#fff; padding:10px; border-radius:8px; font-size:12px;">
          <button class="btn-primary" onclick="copyRef()">Копировать</button>
        </div>
      </div>
      
      <div class="profile-card">
        <h3 style="margin-bottom: 16px;">Ваши друзья</h3>
        <div id="friends-list" style="display:flex; flex-direction:column; gap:8px;"></div>
      </div>
    </div>
  </div>

  <!-- ЭКРАН: КОШЕЛЕК -->
  <div id="screen-wallet" class="screen">
    <div class="game-header">
      <button class="back-btn" onclick="closeScreen('screen-wallet')">←</button>
      <h2>Кошелек</h2>
    </div>
    <div class="profile-layout">
      <div class="wallet-tabs">
        <button class="active">Пополнить</button>
        <button>Вывести</button>
      </div>
      <div class="pay-methods">
        <div class="pay-card">💎<br><span>GRAM</span></div>
        <div class="pay-card">⭐<br><span>Stars</span></div>
        <div class="pay-card">🎁<br><span>Подарком</span></div>
      </div>
    </div>
  </div>

  <!-- ЭКРАН: ИГРА -->
  <div id="screen-game" class="screen">
    <div class="game-header">
      <button class="back-btn" onclick="closeScreen('screen-game')">←</button>
      <h2 id="game-title"></h2>
    </div>
    <div id="game-body"></div>
  </div>

  <div id="toast" class="toast"></div>
  <script src="app.js?v=7"></script>
</body>
</html>
