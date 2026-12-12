const GAMES = [
  { id:"slots",   emoji:"🎰", name:"Слоты",   desc:"x2–x20",   hot:true },
  { id:"mines",   emoji:"💣", name:"Мины",    desc:"в разработке" },
  { id:"crash",   emoji:"🚀", name:"Краш",    desc:"в разработке" },
  { id:"roulette",emoji:"🎡", name:"Рулетка", desc:"в разработке" },
  { id:"dice",    emoji:"🎲", name:"Кубик",   desc:"до x6" },
  { id:"coin",    emoji:"🪙", name:"Монетка", desc:"x2" },
  { id:"wheel",   emoji:"🎯", name:"Колесо",  desc:"в разработке" },
];

function renderCatalog(onClick) {
  const grid = document.getElementById("catalog-grid");
  if (!grid) return;
  grid.innerHTML = "";
  GAMES.forEach(g => {
    const card = document.createElement("div");
    card.className = "game-card" + (g.hot ? " hot" : "");
    card.innerHTML = `
      ${g.hot ? '<span class="badge">HOT</span>' : ''}
      <span class="emoji">${g.emoji}</span>
      <div class="name">${g.name}</div>
      <div class="desc">${g.desc}</div>`;
    card.onclick = () => onClick(g);
    grid.appendChild(card);
  });
}