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


def spend_bar_percent(amount: object, verified_total: object) -> float:
    """Return a category's share of verified spend as a percentage."""
    try:
        total = Decimal(str(verified_total))
        value = Decimal(str(amount))
        if not total.is_finite() or not value.is_finite() or total <= 0 or value <= 0:
            return 0.0
        return float(value / total * 100)
    except (InvalidOperation, TypeError, ValueError):
        return 0.0


def spend_bar_label(amount: object, verified_total: object) -> str:
    """Format the category amount against the total, without a percentage."""
    return f"Rs {format_amount(amount) or '0.00'} / {format_amount(verified_total) or '0.00'}"


def build_game_html(run_id: str = "default", ready: bool = False, initial_score: int = 0, initial_best: int = 0) -> str:
    """Return a self-contained, original canvas runner for the waiting state."""
    safe_run_id = json.dumps(str(run_id))
    ready_flag = "true" if ready else "false"
    return f'''<!doctype html><html><head><meta charset="utf-8"><style>
:root {{ color-scheme: light; }} body {{ margin:0; font-family:system-ui,sans-serif; color:#172033; background:#fff; }}
.game-card {{ border:1px solid #dbe3ee; border-radius:14px; padding:12px; background:#fff; box-shadow:0 3px 14px rgba(31,41,55,.08); }}
.game-title {{ font-weight:800; margin-bottom:8px; }} .ready-chip {{ display:none; color:#166534; background:#dcfce7; border:1px solid #86efac; border-radius:999px; padding:4px 8px; margin-bottom:8px; font-size:.8rem; font-weight:700; cursor:pointer; }}
.game-hud {{ display:flex; justify-content:space-between; gap:8px; padding:5px 8px; margin-bottom:6px; border-radius:7px; background:#f8fafc; color:#334155; font-size:.8rem; font-variant-numeric:tabular-nums; }}
.game-bar {{ display:flex; gap:8px; align-items:center; margin-top:8px; flex-wrap:wrap; }} button {{ border:1px solid #cbd5e1; border-radius:8px; padding:6px 12px; background:#f8fafc; color:#172033; cursor:pointer; font-weight:700; }}
button:hover,button:focus {{ border-color:#2563eb; outline:2px solid rgba(37,99,235,.2); }} #score {{ margin-left:auto; color:#526071; font-size:.85rem; }}
#game {{ width:100%; height:180px; display:block; background:#f1f5f9; border-radius:9px; outline:none; }} #message {{ color:#526071; font-size:.85rem; min-height:1.2em; }}
#ready-overlay {{ display:none; position:absolute; inset:0; align-items:center; justify-content:center; background:rgba(255,255,255,.92); border-radius:9px; text-align:center; color:#172033; }} #ready-overlay .overlay-box {{ padding:14px; }} #ready-overlay button {{ margin:4px; }} .canvas-wrap {{ position:relative; }}
</style></head><body><div class="game-card" tabindex="0" id="runner"><div class="game-title">Waiting? Play a quick game</div>
<div id="ready-chip" class="ready-chip">Results ready - See results</div><div class="game-hud"><span id="score">Score: {int(initial_score)} · Distance: 0 m</span><span id="best">Best: {int(initial_best)} · Best distance: 0 m</span></div><div class="canvas-wrap"><canvas id="game" aria-label="Original lion runner game"></canvas><div id="ready-overlay"><div class="overlay-box"><strong>Results are ready</strong><div><button id="see-results" type="button">See results</button><button id="continue-playing" type="button">Continue playing</button><button id="hide-game" type="button">Hide game</button></div></div></div></div>
<div class="game-bar"><button id="start" type="button">Start</button><button id="stop" type="button">Stop</button><button id="restart" type="button">Restart</button><button id="mute" type="button" aria-label="Mute">🔊</button><span id="best-bottom">Best: {int(initial_best)} · Best distance: 0 m</span></div><div id="message">Press Start to play. Space, Up arrow, or click the game to jump.</div></div>
<script>(() => {{
const root=document.getElementById('runner'),canvas=document.getElementById('game'),ctx=canvas.getContext('2d'),startButton=document.getElementById('start'),stopButton=document.getElementById('stop'),restartButton=document.getElementById('restart'),muteButton=document.getElementById('mute'),scoreLabel=document.getElementById('score'),bestLabel=document.getElementById('best'),bestBottomLabel=document.getElementById('best-bottom'),message=document.getElementById('message'),overlay=document.getElementById('ready-overlay'),readyChip=document.getElementById('ready-chip');
const runId={safe_run_id},readyFlag={ready_flag},readyStorageKey='bill-game-ready-'+runId,hiddenStorageKey='bill-game-hidden-'+runId;
const gravity=1100,jumpVelocity=-430,startSpeed=155,FIRST_OBSTACLE_DELAY = 1.5,MIN_JUMP_GAP_MULTIPLIER = 1.2,DISTANCE_PER_SECOND=100/27,ROAR_MILESTONE=100;
let running=false,gameOver=false,animation=0,last=0,runElapsed=0,spawnCooldown=0,firstObstaclePassed=false,score=Number(sessionStorage.getItem('bill-game-score-'+runId))||{int(initial_score)},best={int(initial_best)},distance=0,bestDistance=0,nextRoarDistance=ROAR_MILESTONE,roarUntil=0,shakeUntil=0,recordBanner='',recordUntil=0,scoreRecordShown=false,distanceRecordShown=false,muted=false,audioContext=null,readyShown=sessionStorage.getItem(readyStorageKey)==='1';
let storedDistance=0; try {{ storedDistance=Number(sessionStorage.getItem('bill-game-distance-'+runId))||0; }} catch(error) {{ storedDistance=0; }} distance=storedDistance;
const player={{x:32,y:0,w:34,h:42,vy:0,runTime:0}},obstacles=[];
function safeRead(key,fallback) {{ try {{ const value=Number(localStorage.getItem(key)); return Number.isFinite(value)?value:fallback; }} catch(error) {{ return fallback; }} }}
function safeWrite(key,value) {{ try {{ localStorage.setItem(key,String(value)); }} catch(error) {{}} }}
best=safeRead('bill-game-best-score',best); bestDistance=safeRead('bill-game-best-distance',bestDistance);
function resize() {{ const ratio=window.devicePixelRatio||1,rect=canvas.getBoundingClientRect(); canvas.width=rect.width*ratio; canvas.height=rect.height*ratio; ctx.setTransform(ratio,0,0,ratio,0,0); }}
function ground() {{ return canvas.getBoundingClientRect().height-20; }} function speed() {{ return Math.min(330,startSpeed+runElapsed*9); }}
function minimumObstacleGap(currentSpeed) {{ return MIN_JUMP_GAP_MULTIPLIER*currentSpeed*(2*Math.abs(jumpVelocity)/gravity); }}
function randomSpawnCooldown(currentSpeed) {{ return (minimumObstacleGap(currentSpeed)+70+Math.random()*130)/currentSpeed; }}
function updateHud() {{ scoreLabel.textContent='Score: '+score+' · Distance: '+Math.floor(distance)+' m'; bestLabel.textContent='Best: '+best+' · Best distance: '+Math.floor(bestDistance)+' m'; bestBottomLabel.textContent='Best: '+best+' · Best distance: '+Math.floor(bestDistance)+' m'; try {{ sessionStorage.setItem('bill-game-score-'+runId,String(score)); sessionStorage.setItem('bill-game-distance-'+runId,String(distance)); }} catch(error) {{}} }}
function announceRecord(kind,oldBest) {{ if (kind==='score' && scoreRecordShown || kind==='distance' && distanceRecordShown) return; if(kind==='score') scoreRecordShown=true; else distanceRecordShown=true; recordBanner=oldBest===0?'First record set!':'NEW RECORD!'; recordUntil=performance.now()+1800; }}
function checkRecords() {{ if(score>best) {{ const old=best; best=score; safeWrite('bill-game-best-score',best); announceRecord('score',old); }} if(distance>bestDistance) {{ const old=bestDistance; bestDistance=distance; safeWrite('bill-game-best-distance',bestDistance); announceRecord('distance',old); }} }}
function reset(preserveScore) {{ if(!preserveScore) {{ score=0; distance=0; }} runElapsed=0; spawnCooldown=0; firstObstaclePassed=false; nextRoarDistance=ROAR_MILESTONE; roarUntil=0; shakeUntil=0; recordBanner=''; recordUntil=0; scoreRecordShown=false; distanceRecordShown=false; obstacles.length=0; player.y=ground()-player.h; player.vy=0; player.runTime=0; gameOver=false; updateHud(); message.textContent='Press Start to play. Space, Up arrow, or click the game to jump.'; draw(); }}
function ensureAudio() {{ try {{ if(!audioContext) audioContext=new (window.AudioContext||window.webkitAudioContext)(); if(audioContext.state==='suspended') audioContext.resume(); }} catch(error) {{ audioContext=null; }} }}
function playRoar() {{ if(muted||!audioContext) return; try {{ const now=audioContext.currentTime,g=audioContext.createGain(),o=audioContext.createOscillator(),n=audioContext.createBufferSource(),buffer=audioContext.createBuffer(1,audioContext.sampleRate*.25,audioContext.sampleRate),data=buffer.getChannelData(0); for(let i=0;i<data.length;i++) data[i]=(Math.random()*2-1)*.25; const ng=audioContext.createGain(); o.type='sawtooth'; o.frequency.setValueAtTime(110,now); o.frequency.exponentialRampToValueAtTime(55,now+.35); g.gain.setValueAtTime(.0001,now); g.gain.exponentialRampToValueAtTime(.15,now+.03); g.gain.exponentialRampToValueAtTime(.0001,now+.45); ng.gain.value=.12; n.buffer=buffer; o.connect(g).connect(audioContext.destination); n.connect(ng).connect(audioContext.destination); o.start(now); n.start(now); o.stop(now+.5); n.stop(now+.3); }} catch(error) {{}} }}
function triggerRoar() {{ roarUntil=performance.now()+1000; shakeUntil=performance.now()+300; playRoar(); }}
function startRun(resetState) {{ running=false; cancelAnimationFrame(animation); ensureAudio(); if(resetState) reset(false); running=true; message.textContent='Running — Space, Up arrow, or click the game to jump.'; root.focus(); last=performance.now(); animation=requestAnimationFrame(frame); }}
function jump() {{ if (gameOver) startRun(true); if(!running) return; if(player.y>=ground()-player.h-1) player.vy=jumpVelocity; root.focus(); }}
function spawn() {{ const type=Math.floor(Math.random()*3),shape=type===0?'small_cactus':type===1?'tall_cactus':'rock',height=type===0?22:type===1?42:15; obstacles.push({{x:canvas.getBoundingClientRect().width+8,y:ground()-height,w:type===2?25:16,h:height,shape}}); }}
function collides(a,b) {{ return a.x<b.x+b.w&&a.x+a.w>b.x&&a.y<b.y+b.h&&a.y+a.h>b.y; }}
function drawLion() {{ const x=player.x,y=player.y,leg=Math.sin(player.runTime*16)>0?3:-3; ctx.strokeStyle='#7a4b20';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x+4,y+24);ctx.lineTo(x-5,y+16);ctx.stroke();ctx.fillStyle='#d99a24';ctx.beginPath();ctx.ellipse(x+17,y+25,16,12,0,0,Math.PI*2);ctx.fill();ctx.fillStyle='#8b5a2b';ctx.beginPath();ctx.arc(x+22,y+11,13,0,Math.PI*2);ctx.fill();ctx.fillStyle='#d99a24';ctx.beginPath();ctx.arc(x+22,y+11,9,0,Math.PI*2);ctx.fill();ctx.beginPath();ctx.moveTo(x+13,y+2);ctx.lineTo(x+16,y-5);ctx.lineTo(x+20,y+3);ctx.fill();ctx.fillStyle='#172033';ctx.beginPath();ctx.arc(x+25,y+9,1.8,0,Math.PI*2);ctx.fill();ctx.strokeStyle='#7a4b20';ctx.lineWidth=4;ctx.beginPath();ctx.moveTo(x+10,y+34);ctx.lineTo(x+10+leg,y+42);ctx.moveTo(x+24,y+34);ctx.lineTo(x+24-leg,y+42);ctx.stroke(); if(performance.now()<roarUntil) {{ ctx.fillStyle='#351b12';ctx.beginPath();ctx.ellipse(x+29,y+17,5,3,0,0,Math.PI*2);ctx.fill(); }} }}
function drawObstacle(o) {{ ctx.fillStyle=o.shape==='rock'?'#64748b':'#3f8f53';if(o.shape==='rock'){{ctx.beginPath();ctx.moveTo(o.x,o.y+o.h);ctx.lineTo(o.x+7,o.y+3);ctx.lineTo(o.x+o.w-4,o.y);ctx.lineTo(o.x+o.w,o.y+o.h);ctx.closePath();ctx.fill();}}else{{ctx.fillRect(o.x,o.y,o.w,o.h);ctx.fillRect(o.x-5,o.y+10,5,5);if(o.shape==='tall_cactus')ctx.fillRect(o.x+o.w,o.y+18,6,5);}}}}
function draw() {{ const width=canvas.getBoundingClientRect().width,height=canvas.getBoundingClientRect().height,now=performance.now();ctx.save();if(now<shakeUntil)ctx.translate((Math.random()-.5)*4,(Math.random()-.5)*3);ctx.clearRect(0,0,width,height);ctx.fillStyle='#cbd5e1';ctx.fillRect(0,ground(),width,2);drawLion();obstacles.forEach(drawObstacle);if(now<roarUntil){{ctx.fillStyle='#9a3412';ctx.font='800 16px system-ui';ctx.textAlign='center';ctx.fillText('ROAR!',player.x+22,player.y-12);}}if(now<recordUntil){{ctx.fillStyle='#166534';ctx.font='800 15px system-ui';ctx.textAlign='center';ctx.fillText(recordBanner,width/2,24);ctx.fillStyle='#f59e0b';for(let i=0;i<10;i++){{ctx.fillRect((width/2)+(i-5)*12,35+Math.sin(now/90+i)*8,4,4);}}}}if(gameOver){{ctx.fillStyle='rgba(255,255,255,.84)';ctx.fillRect(0,0,width,height);ctx.fillStyle='#172033';ctx.font='700 15px system-ui';ctx.textAlign='center';ctx.fillText('Game over - press Restart',width/2,height/2-8);ctx.font='600 12px system-ui';ctx.fillText('Distance: '+Math.floor(distance)+' m · Score: '+score,width/2,height/2+14);}}ctx.restore(); }}
function frame(now) {{ if(!running)return;const dt=Math.min((now-last)/1000,.05);last=now;runElapsed+=dt;player.runTime+=dt;const gentleSpeedFactor=1+Math.min(.8,runElapsed*.01);distance+=DISTANCE_PER_SECOND*dt*gentleSpeedFactor;checkRecords();if(firstObstaclePassed&&distance>=nextRoarDistance){{while(distance>=nextRoarDistance)nextRoarDistance+=ROAR_MILESTONE;triggerRoar();}}updateHud();player.vy+=gravity*dt;player.y+=player.vy*dt;if(player.y>ground()-player.h){{player.y=ground()-player.h;player.vy=0;}}spawnCooldown-=dt;if(runElapsed>=FIRST_OBSTACLE_DELAY&&spawnCooldown<=0){{spawn();spawnCooldown=randomSpawnCooldown(speed());}}obstacles.forEach(o=>o.x-=speed()*dt);while(obstacles.length&&obstacles[0].x<-35){{obstacles.shift();firstObstaclePassed=true;score+=1;checkRecords();updateHud();}}if(obstacles.some(o=>collides(player,o))){{running=false;gameOver=true;checkRecords();updateHud();message.textContent='Game over - press Restart.';draw();return;}}draw();animation=requestAnimationFrame(frame); }}
function scrollToResults() {{ try {{ window.parent.document.getElementById('summary-anchor').scrollIntoView({{behavior:'smooth'}}); }}catch(error){{try{{window.parent.postMessage({{type:'bill-game-see-results'}},'*');}}catch(ignored){{}}}} }}
function showReady() {{ if(readyShown)return;readyShown=true;running=false;cancelAnimationFrame(animation);message.textContent='Paused - results ready';overlay.style.display='flex';sessionStorage.setItem(readyStorageKey,'1'); }} function checkReady() {{ let found=false;try{{found=!!window.parent.document.getElementById('results-ready-marker');}}catch(error){{}}if(found||readyFlag)showReady(); }}
document.getElementById('see-results').addEventListener('click',scrollToResults);document.getElementById('continue-playing').addEventListener('click',()=>{{overlay.style.display='none';readyChip.style.display='block';startRun(false);}});document.getElementById('hide-game').addEventListener('click',()=>{{sessionStorage.setItem(hiddenStorageKey,'1');root.style.display='none';document.body.style.height='1px';}});readyChip.addEventListener('click',scrollToResults);
startButton.addEventListener('click',()=>{{if(gameOver)startRun(true);else if(!running)startRun(false);}});stopButton.addEventListener('click',()=>{{running=false;cancelAnimationFrame(animation);if(!gameOver)message.textContent='Paused — press Start to continue.';}});restartButton.addEventListener('click', () => startRun(true));muteButton.addEventListener('click',()=>{{muted=!muted;muteButton.textContent=muted?'🔇':'🔊';if(!muted&&running)ensureAudio();}});
root.addEventListener('keydown',event=>{{if(event.code==='Space'||event.code==='ArrowUp'){{event.preventDefault();jump();}}}});canvas.addEventListener('click',jump);canvas.addEventListener('touchstart',event=>{{event.preventDefault();jump();}},{{passive:false}});window.addEventListener('resize',()=>{{resize();reset(true);}});resize();reset(readyFlag);if(readyShown)readyChip.style.display='block';setInterval(checkReady,500);checkReady();if(sessionStorage.getItem(hiddenStorageKey)==='1'){{root.style.display='none';document.body.style.height='1px';}}
}})();</script></body></html>'''
