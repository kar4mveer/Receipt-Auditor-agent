"""Small, testable helpers for the local Streamlit interface."""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation


MAX_UPLOADS = 20


def elapsed_seconds(started: float, now: float) -> float:
    """Return a non-negative elapsed duration from one monotonic clock."""
    return max(0.0, now - started)


def format_amount(value: object) -> str:
    """Format a UI amount consistently with two decimal places."""
    if value in (None, ""):
        return ""
    try:
        return f"{Decimal(str(value)):,.2f}"
    except (InvalidOperation, ValueError):
        return str(value)


def compact_total_text(value: object) -> str:
    return f"Total: {format_amount(value)}"


def build_game_html(run_id: str = "default", ready: bool = False, initial_score: int = 0, initial_best: int = 0) -> str:
    """Return a self-contained, original canvas runner for the waiting state."""
    safe_run_id = json.dumps(str(run_id))
    ready_flag = "true" if ready else "false"
    return f'''<!doctype html>
<html><head><meta charset="utf-8"><style>
  :root {{ color-scheme: light; }}
  body {{ margin:0; font-family: system-ui, sans-serif; color:#172033; background:#fff; }}
  .game-card {{ border:1px solid #dbe3ee; border-radius:14px; padding:12px; background:#fff; box-shadow:0 3px 14px rgba(31,41,55,.08); }}
  .game-title {{ font-weight:800; margin-bottom:8px; }}
  .ready-chip {{ display:none; color:#166534; background:#dcfce7; border:1px solid #86efac; border-radius:999px; padding:4px 8px; margin-bottom:8px; font-size:.8rem; font-weight:700; cursor:pointer; }}
  .game-bar {{ display:flex; gap:8px; align-items:center; margin-top:8px; }}
  button {{ border:1px solid #cbd5e1; border-radius:8px; padding:6px 12px; background:#f8fafc; color:#172033; cursor:pointer; font-weight:700; }}
  button:hover, button:focus {{ border-color:#2563eb; outline:2px solid rgba(37,99,235,.2); }}
  #score {{ margin-left:auto; color:#526071; font-size:.9rem; }}
  #game {{ width:100%; height:180px; display:block; background:#f1f5f9; border-radius:9px; outline:none; }}
  #message {{ color:#526071; font-size:.85rem; min-height:1.2em; }}
  #ready-overlay {{ display:none; position:absolute; inset:0; align-items:center; justify-content:center; background:rgba(255,255,255,.92); border-radius:9px; text-align:center; color:#172033; }}
  #ready-overlay .overlay-box {{ padding:14px; }}
  #ready-overlay button {{ margin:4px; }}
  .canvas-wrap {{ position:relative; }}
</style></head><body>
  <div class="game-card" tabindex="0" id="runner">
    <div class="game-title">Waiting? Play a quick game</div>
    <div id="ready-chip" class="ready-chip">Results ready - See results</div>
    <div class="canvas-wrap"><canvas id="game" aria-label="Original lion runner game"></canvas><div id="ready-overlay"><div class="overlay-box"><strong>Results are ready</strong><div><button id="see-results" type="button">See results</button><button id="continue-playing" type="button">Continue playing</button><button id="hide-game" type="button">Hide game</button></div></div></div></div>
    <div class="game-bar"><button id="start" type="button">Start</button><button id="stop" type="button">Stop</button><button id="restart" type="button">Restart</button><span id="score">Score: {int(initial_score)} · Best: {int(initial_best)}</span></div>
    <div id="message">Press Start to play. Space, Up arrow, or click the game to jump.</div>
  </div>
<script>
(() => {{
  const root = document.getElementById('runner');
  const canvas = document.getElementById('game');
  const ctx = canvas.getContext('2d');
  const startButton = document.getElementById('start');
  const stopButton = document.getElementById('stop');
  const restartButton = document.getElementById('restart');
  const scoreLabel = document.getElementById('score');
  const message = document.getElementById('message');
  const overlay = document.getElementById('ready-overlay');
  const readyChip = document.getElementById('ready-chip');
  const runId = {safe_run_id};
  const readyFlag = {ready_flag};
  const readyStorageKey = 'bill-game-ready-' + runId;
  const hiddenStorageKey = 'bill-game-hidden-' + runId;
  let running = false, gameOver = false, animation = 0, score = Number(sessionStorage.getItem('bill-game-score-' + runId)) || {int(initial_score)}, best = Number(sessionStorage.getItem('bill-game-best-' + runId)) || {int(initial_best)}, last = 0, runElapsed = 0, spawnCooldown = 0, readyShown = sessionStorage.getItem(readyStorageKey) === '1';
  const player = {{ x: 32, y: 0, w: 34, h: 42, vy: 0, runTime: 0 }};
  const obstacles = [];
  const gravity = 1100, jumpVelocity = -430, startSpeed = 155;
  const FIRST_OBSTACLE_DELAY = 1.5;
  const MIN_JUMP_GAP_MULTIPLIER = 1.2;
  function resize() {{ const ratio = window.devicePixelRatio || 1; const rect = canvas.getBoundingClientRect(); canvas.width = rect.width * ratio; canvas.height = rect.height * ratio; ctx.setTransform(ratio,0,0,ratio,0,0); }}
  function ground() {{ return canvas.getBoundingClientRect().height - 20; }}
  function speed() {{ return Math.min(330, startSpeed + runElapsed * 9); }}
  function minimumObstacleGap(currentSpeed) {{ return MIN_JUMP_GAP_MULTIPLIER * currentSpeed * (2 * Math.abs(jumpVelocity) / gravity); }}
  function randomSpawnCooldown(currentSpeed) {{ return (minimumObstacleGap(currentSpeed) + 70 + Math.random() * 130) / currentSpeed; }}
  function updateScore() {{ scoreLabel.textContent = 'Score: ' + score + ' · Best: ' + best; sessionStorage.setItem('bill-game-score-' + runId, String(score)); sessionStorage.setItem('bill-game-best-' + runId, String(best)); }}
  function reset(preserveScore) {{ if (!preserveScore) score = 0; runElapsed = 0; spawnCooldown = 0; obstacles.length = 0; player.y = ground() - player.h; player.vy = 0; player.runTime = 0; gameOver = false; updateScore(); message.textContent = 'Press Start to play. Space, Up arrow, or click the game to jump.'; draw(); }}
  function startRun(resetState) {{ running=false; cancelAnimationFrame(animation); if (resetState) reset(); running=true; message.textContent='Running — Space, Up arrow, or click the game to jump.'; root.focus(); last=performance.now(); animation=requestAnimationFrame(frame); }}
  function jump() {{ if (gameOver) startRun(true); if (!running) return; if (player.y >= ground() - player.h - 1) player.vy = jumpVelocity; root.focus(); }}
  function spawn() {{ const type = Math.floor(Math.random() * 3); const shape = type === 0 ? 'small_cactus' : type === 1 ? 'tall_cactus' : 'rock'; const height = type === 0 ? 22 : type === 1 ? 42 : 15; obstacles.push({{ x: canvas.getBoundingClientRect().width + 8, y: ground() - height, w: type === 2 ? 25 : 16, h: height, shape }}); }}
  function collides(a,b) {{ return a.x < b.x+b.w && a.x+a.w > b.x && a.y < b.y+b.h && a.y+a.h > b.y; }}
  function drawLion() {{ const x = player.x, y = player.y, leg = Math.sin(player.runTime * 16) > 0 ? 3 : -3; ctx.strokeStyle='#7a4b20'; ctx.lineWidth=3; ctx.beginPath(); ctx.moveTo(x+4,y+24); ctx.lineTo(x-5,y+16); ctx.stroke(); ctx.fillStyle='#d99a24'; ctx.beginPath(); ctx.ellipse(x+17,y+25,16,12,0,0,Math.PI*2); ctx.fill(); ctx.fillStyle='#8b5a2b'; ctx.beginPath(); ctx.arc(x+22,y+11,13,0,Math.PI*2); ctx.fill(); ctx.fillStyle='#d99a24'; ctx.beginPath(); ctx.arc(x+22,y+11,9,0,Math.PI*2); ctx.fill(); ctx.beginPath(); ctx.moveTo(x+13,y+2); ctx.lineTo(x+16,y-5); ctx.lineTo(x+20,y+3); ctx.fill(); ctx.fillStyle='#172033'; ctx.beginPath(); ctx.arc(x+25,y+9,1.8,0,Math.PI*2); ctx.fill(); ctx.strokeStyle='#7a4b20'; ctx.lineWidth=4; ctx.beginPath(); ctx.moveTo(x+10,y+34); ctx.lineTo(x+10+leg,y+42); ctx.moveTo(x+24,y+34); ctx.lineTo(x+24-leg,y+42); ctx.stroke(); }}
  function drawObstacle(o) {{ ctx.fillStyle = o.shape === 'rock' ? '#64748b' : '#3f8f53'; if (o.shape === 'rock') {{ ctx.beginPath(); ctx.moveTo(o.x,o.y+o.h); ctx.lineTo(o.x+7,o.y+3); ctx.lineTo(o.x+o.w-4,o.y); ctx.lineTo(o.x+o.w,o.y+o.h); ctx.closePath(); ctx.fill(); }} else {{ ctx.fillRect(o.x,o.y,o.w,o.h); ctx.fillRect(o.x-5,o.y+10,5,5); if (o.shape === 'tall_cactus') ctx.fillRect(o.x+o.w, o.y+18, 6, 5); }} }}
  function draw() {{ const width = canvas.getBoundingClientRect().width; ctx.clearRect(0,0,width,canvas.getBoundingClientRect().height); ctx.fillStyle='#cbd5e1'; ctx.fillRect(0,ground(),width,2); drawLion(); obstacles.forEach(drawObstacle); if (gameOver) {{ ctx.fillStyle='rgba(255,255,255,.82)'; ctx.fillRect(0,0,width,canvas.getBoundingClientRect().height); ctx.fillStyle='#172033'; ctx.font='700 16px system-ui'; ctx.textAlign='center'; ctx.fillText('Game over - press Restart', width/2, canvas.getBoundingClientRect().height/2); }} }}
  function frame(now) {{ if (!running) return; const dt = Math.min((now-last)/1000,.05); last = now; runElapsed += dt; player.runTime += dt; player.vy += gravity*dt; player.y += player.vy*dt; if (player.y > ground()-player.h) {{ player.y=ground()-player.h; player.vy=0; }} spawnCooldown -= dt; if (runElapsed >= FIRST_OBSTACLE_DELAY && spawnCooldown <= 0) {{ spawn(); spawnCooldown = randomSpawnCooldown(speed()); }} obstacles.forEach(o => o.x -= speed()*dt); while (obstacles.length && obstacles[0].x < -35) {{ obstacles.shift(); score += 1; best = Math.max(best, score); updateScore(); }} if (obstacles.some(o => collides(player,o))) {{ running=false; gameOver=true; best=Math.max(best,score); updateScore(); message.textContent='Game over - press Restart.'; draw(); return; }} draw(); animation=requestAnimationFrame(frame); }}
  function scrollToResults() {{ try {{ window.parent.document.getElementById('summary-anchor').scrollIntoView({{behavior:'smooth'}}); }} catch (error) {{ try {{ window.parent.postMessage({{type:'bill-game-see-results'}}, '*'); }} catch (ignored) {{}} }} }}
  function showReady() {{ if (readyShown) return; readyShown=true; running=false; cancelAnimationFrame(animation); message.textContent='Paused - results ready'; overlay.style.display='flex'; sessionStorage.setItem(readyStorageKey, '1'); }}
  function checkReady() {{ let found=false; try {{ found=!!window.parent.document.getElementById('results-ready-marker'); }} catch (error) {{}} if (found || readyFlag) showReady(); }}
  document.getElementById('see-results').addEventListener('click', scrollToResults);
  document.getElementById('continue-playing').addEventListener('click', () => {{ overlay.style.display='none'; readyChip.style.display='block'; startRun(false); }});
  document.getElementById('hide-game').addEventListener('click', () => {{ sessionStorage.setItem(hiddenStorageKey, '1'); root.style.display='none'; document.body.style.height='1px'; }});
  readyChip.addEventListener('click', scrollToResults);
  startButton.addEventListener('click', () => {{ if (gameOver) startRun(true); else if (!running) startRun(false); }});
  stopButton.addEventListener('click', () => {{ running=false; cancelAnimationFrame(animation); if (!gameOver) message.textContent='Paused — press Start to continue.'; }});
  restartButton.addEventListener('click', () => startRun(true));
  root.addEventListener('keydown', (event) => {{ if (event.code === 'Space' || event.code === 'ArrowUp') {{ event.preventDefault(); jump(); }} }});
  canvas.addEventListener('click', jump); canvas.addEventListener('touchstart', (event) => {{ event.preventDefault(); jump(); }}, {{ passive:false }}); window.addEventListener('resize', () => {{ resize(); reset(true); }}); resize(); reset(readyFlag); if (readyShown) readyChip.style.display='block'; setInterval(checkReady, 500); checkReady();
  if (sessionStorage.getItem(hiddenStorageKey) === '1') {{ root.style.display='none'; document.body.style.height='1px'; }}
}})();
</script></body></html>'''
