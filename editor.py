"""Pixel-Editor: eigene Designs zeichnen. Gespeichert in mydesigns.json neben dieser Datei."""
import json
import re
import sys
import threading
from pathlib import Path

from designs import ANIMS, CARDS, CATALOG, W, H


def _folder():
    """Gepackt liegt __file__ im Paket. Dann zaehlt der Ordner, in dem die App (oder Datei) liegt."""
    if not getattr(sys, "frozen", False):
        return Path(__file__).parent
    exe = Path(sys.executable)
    return next((p.parent for p in exe.parents if p.suffix == ".app"), exe.parent)


STORE = _folder() / "mydesigns.json"
MINE = {}  # id -> {"name", "speed", "frames": [[11 Strings aus 44x "0"/"1"]]}
_lock = threading.Lock()


def _register(key, d):
    """Ein Bild = Karte (Effekt waehlbar), mehrere Bilder = Animation."""
    _unregister(key)
    frames = [{(x, y) for y, row in enumerate(f) for x, c in enumerate(row) if c == "1"} for f in d["frames"]]
    CATALOG[key] = (ANIMS if len(frames) > 1 else CARDS)[key] = (d["name"], frames, d["speed"])
    MINE[key] = d


def _unregister(key):
    for table in (ANIMS, CARDS, CATALOG, MINE):
        table.pop(key, None)


def _write():
    tmp = STORE.with_suffix(".tmp")
    tmp.write_text(json.dumps(MINE, indent=1))
    tmp.replace(STORE)


def _check(data):
    """Prueft ein Design und gibt es bereinigt zurueck. ValueError bei ungueltigen Daten."""
    if not isinstance(data, dict):
        raise ValueError("Ungueltiges Design.")
    name = str(data.get("name", "")).strip()[:30]
    if not name:
        raise ValueError("Bitte einen Namen eingeben.")
    frames = data.get("frames")
    if not isinstance(frames, list) or not 1 <= len(frames) <= 32:
        raise ValueError("1 bis 32 Bilder sind moeglich.")
    for f in frames:
        if not (isinstance(f, list) and len(f) == H
                and all(isinstance(r, str) and len(r) == W and not set(r) - {"0", "1"} for r in f)):
            raise ValueError("Ungueltiges Bild.")
    if not any("1" in r for f in frames for r in f):
        raise ValueError("Alle Bilder sind leer.")
    speed = min(8, max(1, int(data.get("speed", 4))))
    return {"name": name, "speed": speed, "frames": frames}


def save(data):
    """data: {id?, name, speed, frames} -> id. ValueError bei ungueltigen Daten."""
    design = _check(data)
    with _lock:
        key = data.get("id")
        if key not in MINE:  # eingebaute Designs werden nie ueberschrieben, nur kopiert
            key = next(f"my_{n}" for n in range(1, 10000) if f"my_{n}" not in MINE)
        _register(key, design)
        _write()
    return key


def delete(key):
    with _lock:
        if key not in MINE:
            raise ValueError("Nur eigene Designs koennen geloescht werden.")
        _unregister(key)
        _write()


def rows(key):
    """Bilder eines beliebigen Designs im Editor-Format."""
    name, frames, speed = CATALOG[key]
    return {"name": name, "speed": speed, "own": key in MINE,
            "frames": [["".join("1" if (x, y) in f else "0" for x in range(W)) for y in range(H)] for f in frames]}


def load():
    """Liest STORE. Passt etwas nicht, bleibt die Datei als .defekt.json erhalten und es geht ohne sie weiter."""
    try:
        data = json.loads(STORE.read_text())
        if not isinstance(data, dict) or not all(re.fullmatch("my_[0-9]+", key) for key in data):
            raise ValueError("unerwarteter Aufbau")
        checked = {key: _check(d) for key, d in data.items()}
    except (ValueError, TypeError) as e:
        STORE.replace(STORE.with_suffix(".defekt.json"))  # nichts wegwerfen
        print(f"mydesigns.json war unlesbar, liegt jetzt als mydesigns.defekt.json ({e})")
        return
    for key, d in checked.items():
        _register(key, d)


if STORE.exists():
    load()


PAGE = """<!doctype html><meta charset=utf-8><title>Pixel-Editor</title>
<style>
body{background:#111;color:#ddd;font:14px/1.4 ui-monospace,monospace;margin:0 16px 40px}
h1{font-size:16px}a{color:#f86}
button,select,input{font:inherit;background:#222;color:#ddd;border:1px solid #444;border-radius:4px;padding:4px 8px}
button:hover{border-color:#f43;cursor:pointer}
canvas{background:#000;max-width:100%;touch-action:none;cursor:crosshair;display:block}
#strip{display:flex;gap:6px;overflow-x:auto;margin:8px 0}
#strip canvas{width:132px;flex:none;border:2px solid #333;cursor:pointer}#strip canvas.on{border-color:#f43}
#play{width:220px}.row{display:flex;flex-wrap:wrap;gap:6px;align-items:center;margin:8px 0}
#save{background:#a21;border-color:#f43;font-weight:bold}
</style>
<h1>Pixel-Editor &mdash; <a href="/">zur&uuml;ck zu den Slots</a></h1>
<div class=row><label>Vorlage/Design: <select id=load></select></label> <button id=new>Neu</button></div>
<canvas id=pad width=880 height=220></canvas>
<p>Ziehen malt. Auf einem leuchtenden Pixel beginnen l&ouml;scht. Schwach: das vorige Bild.</p>
<div class=row><button data-shift=-1,0>&larr;</button><button data-shift=1,0>&rarr;</button>
<button data-shift=0,-1>&uarr;</button><button data-shift=0,1>&darr;</button>
<button id=invert>Invertieren</button><button id=wipe>Bild leeren</button><button id=undo>R&uuml;ckg&auml;ngig</button></div>
<div id=strip></div>
<div class=row><button id=dup>Bild kopieren (+)</button><button id=blank>Leeres Bild (+)</button>
<button id=del>Bild l&ouml;schen</button><button id=left>Bild nach vorn</button></div>
<div class=row><canvas id=play width=440 height=110></canvas>
<label>Tempo <select id=speed></select></label></div>
<div class=row><input id=name maxlength=30 placeholder="Name des Designs"> <button id=save>Speichern</button>
<button id=remove>Design l&ouml;schen</button> <span id=msg></span></div>
<script>
const $=id=>document.getElementById(id), W=44, H=11, FPS=__FPS__;
let frames, cur, id, history=[], paint=null, tick=0, timer, dirty=false;
const empty=()=>Array.from({length:H},()=>Array(W).fill(0));
const copy=f=>f.map(r=>r.slice());
const say=t=>$('msg').textContent=t;
function render(cv,f,ghost){const c=cv.getContext('2d'),s=cv.width/W;c.clearRect(0,0,cv.width,cv.height);
  for(let y=0;y<H;y++)for(let x=0;x<W;x++){c.fillStyle=f[y][x]?'#ff3c28':ghost&&ghost[y][x]?'#6a2a20':'#2d1412';
    c.beginPath();c.arc(x*s+s/2,y*s+s/2,s*.4,0,7);c.fill()}}
function draw(){
  render($('pad'),frames[cur],cur?frames[cur-1]:null);
  $('strip').replaceChildren(...frames.map((f,i)=>{const cv=document.createElement('canvas');
    cv.width=264;cv.height=66;cv.className=i===cur?'on':'';cv.title='Bild '+(i+1);
    cv.onclick=()=>{cur=i;history=[];draw()};render(cv,f);return cv}));
  $('remove').disabled=!(id&&id.startsWith('my_'))}
function change(fn){history.push(copy(frames[cur]));if(history.length>50)history.shift();fn();dirty=true;draw()}
function animate(){clearTimeout(timer);tick=(tick+1)%frames.length;render($('play'),frames[tick]);
  timer=setTimeout(animate,1000/FPS[$('speed').value-1])}
let last=null;
const at=e=>{const r=$('pad').getBoundingClientRect();
  return[Math.floor((e.clientX-r.left)/r.width*W),Math.floor((e.clientY-r.top)/r.height*H)]};
function stroke(e){const[x,y]=at(e),[x0,y0]=last||[x,y],n=Math.max(Math.abs(x-x0),Math.abs(y-y0),1);
  for(let i=0;i<=n;i++){const px=Math.round(x0+(x-x0)*i/n),py=Math.round(y0+(y-y0)*i/n);
    if(px>=0&&px<W&&py>=0&&py<H&&frames[cur][py][px]!==paint){frames[cur][py][px]=paint;dirty=true}}
  last=[x,y];render($('pad'),frames[cur],cur?frames[cur-1]:null)}
$('pad').onpointerdown=e=>{const[x,y]=at(e);history.push(copy(frames[cur]));paint=frames[cur][y]?.[x]?0:1;
  last=null;$('pad').setPointerCapture(e.pointerId);stroke(e)};
$('pad').onpointermove=e=>{if(paint!==null)stroke(e)};
$('pad').onpointerup=$('pad').onpointercancel=()=>{paint=null;draw()};
for(const b of document.querySelectorAll('[data-shift]'))b.onclick=()=>{const[dx,dy]=b.dataset.shift.split(',').map(Number);
  change(()=>{const o=frames[cur];frames[cur]=o.map((r,y)=>r.map((_,x)=>o[(y-dy+H)%H][(x-dx+W)%W]))})};
$('invert').onclick=()=>change(()=>frames[cur]=frames[cur].map(r=>r.map(v=>1-v)));
$('wipe').onclick=()=>change(()=>frames[cur]=empty());
$('undo').onclick=()=>{if(history.length){frames[cur]=history.pop();draw()}};
function insert(f){if(frames.length>=32){say('Höchstens 32 Bilder.');return}frames.splice(++cur,0,f);history=[];dirty=true;draw()}
$('dup').onclick=()=>insert(copy(frames[cur]));
$('blank').onclick=()=>insert(empty());
$('del').onclick=()=>{if(frames.length<2)return;frames.splice(cur,1);cur=Math.min(cur,frames.length-1);history=[];dirty=true;draw()};
$('left').onclick=()=>{if(!cur)return;[frames[cur-1],frames[cur]]=[frames[cur],frames[cur-1]];cur--;dirty=true;draw()};
function fresh(){id=null;frames=[empty()];cur=0;history=[];dirty=false;$('name').value='';$('load').value='';say('');draw()}
const mayDiscard=()=>!dirty||confirm('Ungespeicherte Änderungen verwerfen?');
$('new').onclick=()=>{if(mayDiscard())fresh()};
async function list(){const d=(await(await fetch('/api/designs')).json()).designs;
  const all=Object.entries(d).sort((a,b)=>(b[1].group==='mine')-(a[1].group==='mine'));
  $('load').replaceChildren(new Option('— wählen —',''),...all.map(([k,x])=>new Option((x.group==='mine'?'★ ':'')+x.name,k)))}
async function open(key){const x=await(await fetch('/api/frames/'+key)).json();
  frames=x.frames.map(f=>f.map(r=>[...r].map(Number)));cur=0;history=[];dirty=false;id=x.own?key:null;
  $('name').value=x.own?x.name:x.name+' (Kopie)';$('speed').value=x.speed;$('load').value=key;say('');draw()}
$('load').onchange=e=>{const k=e.target.value;if(k&&mayDiscard())open(k)};
async function post(url,body){const r=await fetch(url,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
  return r.json()}
$('save').onclick=async()=>{const x=await post('/api/save',{id,name:$('name').value,speed:+$('speed').value,
    frames:frames.map(f=>f.map(r=>r.join('')))});
  if(x.ok){id=x.id;dirty=false;await list();$('load').value=id;draw()}say(x.message)};
$('remove').onclick=async()=>{if(!confirm('"'+$('name').value+'" wirklich löschen?'))return;
  const x=await post('/api/delete',{id});if(x.ok){await list();fresh()}say(x.message)};
window.onbeforeunload=e=>{if(dirty)e.preventDefault()};
for(let n=1;n<=8;n++)$('speed').add(new Option(n,n));
$('speed').value=4;fresh();list();animate();
</script>"""
