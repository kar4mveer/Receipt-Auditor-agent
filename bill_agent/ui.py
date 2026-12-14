"""Small, testable helpers for the local Streamlit interface."""

from __future__ import annotations


def elapsed_seconds(started: float, now: float) -> float:
    """Return a non-negative elapsed duration from one monotonic clock."""
    return max(0.0, now - started)


def build_game_html() -> str:
    """Return a self-contained, original canvas runner for the waiting state."""
    return r'''<!doctype html>
<html><head><meta charset="utf-8"><style>
  :root { color-scheme: light; }
  body { margin:0; font-family: system-ui, sans-serif; color:#172033; background:#fff; }
  .game-card { border:1px solid #dbe3ee; border-radius:14px; padding:12px; background:#fff; box-shadow:0 3px 14px rgba(31,41,55,.08); }
  .game-title { font-weight:800; margin-bottom:8px; }
  .game-bar { display:flex; gap:8px; align-items:center; margin-top:8px; }
  button { border:1px solid #cbd5e1; border-radius:8px; padding:6px 12px; background:#f8fafc; color:#172033; cursor:pointer; font-weight:700; }
  button:hover, button:focus { border-color:#2563eb; outline:2px solid rgba(37,99,235,.2); }
  #score { margin-left:auto; color:#526071; font-size:.9rem; }
  #game { width:100%; height:160px; display:block; background:#f1f5f9; border-radius:9px; outline:none; }
  #message { color:#526071; font-size:.85rem; min-height:1.2em; }
</style></head><body>
  <div class="game-card" tabindex="0" id="runner">
    <div class="game-title">Waiting? Play a quick game</div>
    <canvas id="game" aria-label="Bill runner game"></canvas>
    <div class="game-bar"><button id="start" type="button">Start</button><button id="stop" type="button">Stop</button><button id="restart" type="button">Restart</button><span id="score">Score: 0</span></div>
    <div id="message">Press Start to play. Space, Up arrow, or click the game to jump.</div>
  </div>
<script>
(() => {
  const root = document.getElementById('runner');
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const startButton = document.getElementById('start');
  const stopButton = document.getElementById('stop');
  const restartButton = document.getElementById('restart');
  const scoreLabel = document.getElementById('score');
  const message = document.getElementById('message');
  let running = false, gameOver = false, animation = 0, score = 0, last = 0;
  const player = { x: 32, y: 0, w: 18, h: 24, vy: 0 };
  const obstacles = [];
  const gravity = 1100, jumpVelocity = -430, speed = 190;
  function resize() { const ratio = window.devicePixelRatio || 1; const rect = canvas.getBoundingClientRect(); canvas.width = rect.width * ratio; canvas.height = rect.height * ratio; ctx.setTransform(ratio,0,0,ratio,0,0); }
  function ground() { return canvas.getBoundingClientRect().height - 18; }
  function reset() { score = 0; obstacles.length = 0; player.y = ground() - player.h; player.vy = 0; gameOver = false; scoreLabel.textContent = 'Score: 0'; message.textContent = 'Press Start to play. Space, Up arrow, or click the game to jump.'; draw(); }
  function jump() { if (!running || gameOver) return; if (player.y >= ground() - player.h - 1) player.vy = jumpVelocity; root.focus(); }
  function spawn() { const height = 14 + Math.random() * 22; obstacles.push({ x: canvas.getBoundingClientRect().width + 8, y: ground() - height, w: 13, h: height }); }
  function collides(a,b) { return a.x < b.x+b.w && a.x+a.w > b.x && a.y < b.y+b.h && a.y+a.h > b.y; }
  function draw() { const width = canvas.getBoundingClientRect().width, height = canvas.getBoundingClientRect().height; ctx.clearRect(0,0,width,height); ctx.fillStyle='#cbd5e1'; ctx.fillRect(0,ground(),width,2); ctx.fillStyle='#2563eb'; ctx.fillRect(player.x,player.y,player.w,player.h); ctx.fillStyle='#f59e0b'; obstacles.forEach(o => ctx.fillRect(o.x,o.y,o.w,o.h)); }
  function frame(now) { if (!running) return; const dt = Math.min((now-last)/1000,.05); last = now; player.vy += gravity*dt; player.y += player.vy*dt; if (player.y > ground()-player.h) { player.y=ground()-player.h; player.vy=0; } if (Math.random() < dt*.75) spawn(); obstacles.forEach(o => o.x -= speed*dt); while (obstacles.length && obstacles[0].x < -30) { obstacles.shift(); score += 1; scoreLabel.textContent = 'Score: ' + score; } if (obstacles.some(o => collides(player,o))) { running=false; gameOver=true; message.textContent='Game over — press Restart, then Start.'; draw(); return; } draw(); animation=requestAnimationFrame(frame); }
  startButton.addEventListener('click', () => { if (gameOver) reset(); if (!running) { running=true; message.textContent='Running — Space, Up arrow, or click to jump.'; root.focus(); last=performance.now(); animation=requestAnimationFrame(frame); } });
  stopButton.addEventListener('click', () => { running=false; cancelAnimationFrame(animation); if (!gameOver) message.textContent='Paused — press Start to continue.'; });
  restartButton.addEventListener('click', () => { running=false; cancelAnimationFrame(animation); reset(); });
  root.addEventListener('keydown', (event) => { if (event.code === 'Space' || event.code === 'ArrowUp') { event.preventDefault(); jump(); } });
  canvas.addEventListener('click', jump); window.addEventListener('resize', () => { resize(); reset(); }); resize(); reset();
})();
</script></body></html>'''
