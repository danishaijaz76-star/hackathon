import random
import sqlite3
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

from flask import Flask, jsonify, request

app = Flask(__name__)
DB = Path.home() / "mehfooz.db"
NEXT_STATUS = {"New": "Team dispatched", "Team dispatched": "Resolved"}


def query(sql, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    with con:
        rows = [dict(r) for r in con.execute(sql, args)]
    con.close()
    return rows


query("""CREATE TABLE IF NOT EXISTS reports (
    id INTEGER PRIMARY KEY, type TEXT, level TEXT, place TEXT,
    detail TEXT, time TEXT, status TEXT)""")


if "map" not in [c["name"] for c in query("PRAGMA table_info(reports)")]:
    query("ALTER TABLE reports ADD COLUMN map TEXT")


def skyline():
    """Draws a night city picture (SVG) for the background."""
    rnd = random.Random(7)
    parts = ["<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 1200 500' preserveAspectRatio='xMidYMax slice'>"]
    x = 0
    while x < 1200:
        w, h = rnd.randint(60, 120), rnd.randint(110, 320)
        parts.append(f"<rect x='{x}' y='{500 - h}' width='{w}' height='{h}' fill='#101c4a'/>")
        for wx in range(x + 10, x + w - 12, 22):
            for wy in range(510 - h, 480, 30):
                if rnd.random() < 0.35:
                    parts.append(f"<rect x='{wx}' y='{wy}' width='9' height='13' fill='#ffc94d'/>")
        x += w + 6
    return "data:image/svg+xml," + quote("".join(parts) + "</svg>")


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mehfooz - Public Safety</title>
<style>
*{box-sizing:border-box}
html{font-size:clamp(16px,.85vw,34px)}
.tile svg,h1 svg{stroke-dasharray:90;animation:draw 3s ease-in-out infinite}
.tile input:checked+span svg{animation:bounce .8s infinite}
.call i{animation:beat 1.8s ease-in-out infinite}
h1 svg{width:3rem;height:3rem}
@keyframes draw{0%{stroke-dashoffset:90}45%,100%{stroke-dashoffset:0}}
@keyframes bounce{50%{transform:translateY(-6px) scale(1.15)}}
@keyframes beat{50%{transform:scale(1.12)}}
#tip{background:rgba(255,196,0,.2);border-left:5px solid #ffc400;border-radius:10px;padding:10px}
body{margin:0;min-height:100vh;color:#fff;font:16px/1.5 "Segoe UI",system-ui,sans-serif;background:url("SKYLINE") bottom/cover fixed,#18245c}
main{max-width:64rem;margin:auto;padding:20px}
header{text-align:center}
h1{font-size:3.2rem;margin:0;text-shadow:0 0 24px #38e8ff}
h2{margin:0 0 12px;font-size:1.25rem}
.cols{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,19rem),1fr));gap:18px}
section{background:rgba(255,255,255,.1);backdrop-filter:blur(6px);border:1px solid rgba(255,255,255,.25);border-radius:20px;padding:18px;margin-bottom:18px}
#sos{position:relative;overflow:hidden;display:flex;align-items:center;justify-content:center;width:11.5rem;height:11.5rem;margin:0;padding:0;border-radius:50%;background:linear-gradient(rgba(0,0,0,.1),rgba(0,0,0,.35)),url(/static/sos.jpg) center/cover,#d50000;text-shadow:0 2px 10px #000;border:7px solid #ff2d20;color:#fff;font-size:2.8rem;font-weight:800;cursor:pointer;animation:pulse 1.5s infinite}
#sos video{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;border-radius:50%;pointer-events:none;z-index:0}
#sos::after{content:"";position:absolute;inset:0;border-radius:50%;background:radial-gradient(circle,rgba(0,0,0,.08) 25%,rgba(0,0,0,.45) 100%);pointer-events:none;z-index:1}
#sos span{position:relative;z-index:2}
@keyframes pulse{0%{box-shadow:0 0 0 0 rgba(255,60,60,.8)}100%{box-shadow:0 0 0 38px rgba(255,60,60,0)}}

input,textarea,.btn{display:block;width:100%;margin-top:10px;padding:12px;border-radius:12px;border:0;font:inherit;background:#fff;color:#141a3c}
.btn{cursor:pointer;font-weight:700;text-align:center;text-decoration:none;background:linear-gradient(90deg,#00b09b,#0072ff);color:#fff}
.grid{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}
.call,.tile span{display:block;text-align:center;border-radius:16px;padding:12px;color:#fff;text-decoration:none;font-weight:700}
.call i,.tile i{display:block;font-size:2.4rem;font-style:normal}
.tile input{position:absolute;opacity:0}
.tile span{background:rgba(255,255,255,.14) center/cover;min-height:7rem;border:2px solid transparent;cursor:pointer;height:100%}
.tile input:checked+span{border-color:#38e8ff;background:rgba(56,232,255,.3)}
.tile input:focus-visible+span{outline:3px solid #fff}
.stats{display:flex;gap:10px;margin-bottom:12px}
.stats div{flex:1;text-align:center;background:rgba(0,0,0,.3);border-radius:12px;padding:8px}
.stats b{display:block;font-size:1.8rem}
.item{background:#fff;color:#141a3c;border-left:8px solid #0072ff;border-radius:12px;padding:12px;margin-top:10px;overflow-wrap:anywhere}
.item.High{border-color:#d50000}
#bg{position:fixed;inset:0;z-index:-1;background:linear-gradient(rgba(6,10,32,.3),rgba(6,10,32,.75)),url(/static/background.jpg) center 35%/cover;animation:zoom 14s ease-in-out infinite alternate}
@keyframes zoom{to{transform:scale(1.15)}}
#bar{position:fixed;top:0;left:0;right:0;height:6px;z-index:5;background:linear-gradient(90deg,#ff1f1f,#1f6bff,#ff1f1f,#1f6bff,#ff1f1f);background-size:200% 100%;animation:slide 2s linear infinite}
@keyframes slide{to{background-position:200% 0}}
.wrap{position:relative;width:max-content;margin:2.5rem auto}
.wrap #sos{margin:0;position:relative}
.wrap i{position:absolute;inset:0;border-radius:50%;border:3px solid #ff3b30;animation:ripple 2.4s ease-out infinite;pointer-events:none;z-index:3}
.wrap i+i{animation-delay:.8s}
.wrap i+i+i{animation-delay:1.6s}
@keyframes ripple{to{transform:scale(1.7);opacity:0}}
#siren{margin-bottom:1.5rem!important}
section{animation:rise .9s ease-out both;box-shadow:0 20px 50px rgba(0,0,0,.45);transition:transform .25s}
section:hover{transform:translateY(-4px)}
@keyframes rise{from{opacity:0;transform:translateY(50px)}}
.call,.tile span,.btn{transition:transform .2s,filter .2s}
.call:hover,.tile span:hover,.btn:hover{transform:scale(1.05);filter:brightness(1.2)}
.tile svg{animation:draw 3s ease-in-out infinite,bounce 1.6s ease-in-out infinite}
h1{animation:glow 2s ease-in-out infinite alternate}
@keyframes glow{to{text-shadow:0 0 45px #38e8ff}}
section{border:2px solid transparent;background:linear-gradient(rgba(14,20,52,.78),rgba(14,20,52,.78)) padding-box,linear-gradient(135deg,#38e8ff,#7b5cff,#ff3b6b) border-box}
h2{display:flex;align-items:center;gap:10px}
h2::before{content:"";width:8px;height:1.4em;border-radius:4px;background:linear-gradient(#38e8ff,#ff3b6b)}
@keyframes spin{to{transform:rotate(360deg)}}
.tile span{box-shadow:inset 0 -5px 0 var(--c)}
.tile svg{width:58px;height:58px;padding:11px;border-radius:50%;background:var(--c);box-shadow:0 0 22px var(--c)}
.tile:nth-child(1){--c:#ff8a00}.tile:nth-child(2){--c:#ff2d55}.tile:nth-child(3){--c:#8e5cff}
.tile:nth-child(4){--c:#00b67a}.tile:nth-child(5){--c:#0091ff}.tile:nth-child(6){--c:#e6a800}
.call{box-shadow:0 8px 24px rgba(0,0,0,.45),inset 0 2px 0 rgba(255,255,255,.35)}
.call i{font-size:2.6rem}
.road{position:relative;height:100px;margin-bottom:18px;overflow:hidden;border-bottom:14px solid #1b2138}
.road::after{content:"";position:absolute;left:0;right:0;bottom:4px;height:3px;background:repeating-linear-gradient(90deg,#ffd84d 0 30px,transparent 30px 60px)}
.amb{position:absolute;bottom:0;left:-200px;width:170px;animation:drive 7s linear infinite}
@keyframes drive{to{left:100%}}
.lamp{animation:blink 1s steps(1) infinite}
@keyframes blink{50%{fill:#2f7bff}}
#bar{display:none}
section{border:1px solid rgba(255,255,255,.14);background:rgba(11,16,36,.82)}
h2::before{display:none}
.tile svg,.tile input:checked+span svg{width:30px;height:30px;padding:0;background:none;box-shadow:none;border-radius:0;animation:none}
.tile span{box-shadow:none;display:flex;flex-direction:column;justify-content:flex-end;align-items:center}
.tile br{display:none}
.tile input:checked+span{border-color:#ff3b30}
.call{box-shadow:none}
.btn{background:#1f6feb}
#siren{background:rgba(11,16,36,.7);border:1px solid #ff3b30}
h1,h1 svg{animation:none}
.wrap i{border-width:2px}
input[type=checkbox]{display:inline;width:auto;margin-right:8px}
</style>
</head>
<body>
<div id="bg"><video src="/static/background.mp4" autoplay muted loop playsinline onloadeddata="this.parentNode.style.background='#060a20'" style="width:100%;height:100%;object-fit:cover;object-position:center 70%;opacity:.7"></video></div>
<div id="bar"></div>
<main>
<header>
  <h1><svg width="44" height="44" viewBox="0 0 24 24" fill="none" stroke="#38e8ff" stroke-width="2"><path d="M12 2l8 3v6c0 5-3.500 9-8 11-4.500-2-8-6-8-11V5z"/><path d="M8 12l3 3 5-6"/></svg> Mehfooz</h1>
  <p>Fast help when every second counts.<br><small>Demo app: in real danger, call 15 or 1122 directly.</small></p>
  <div class="wrap"><i></i><i></i><i></i><button id="sos" type="button"><video id="sos-vid" src="/static/sos.mp4" autoplay muted loop playsinline onerror="this.remove()"></video><span>SOS</span></button></div>
  <p id="status" role="status"></p>
  <button class="btn" id="siren" style="max-width:16rem;margin:auto">Start siren</button>
</header>
<div class="cols">
<div>
<section>
  <h2>Send an alert</h2>
  <input id="place" placeholder="Where are you? (area or landmark)">
  <input id="phone" type="tel" placeholder="Family contact, e.g. 923001234567">
  <a class="btn" id="wa" target="_blank">Send on WhatsApp</a>
</section>
<section>
  <h2>Emergency numbers</h2>
  <div class="grid">
    <a class="call" style="background:#1e56c9" href="tel:15"><i>15</i>Police</a>
    <a class="call" style="background:#00875a" href="tel:1122"><i>1122</i>Rescue</a>
    <a class="call" style="background:#d9480f" href="tel:16"><i>16</i>Fire</a>
    <a class="call" style="background:#b4235a" href="tel:115"><i>115</i>Edhi</a>
  </div>
</section>
</div>
<section>
  <h2>Report an incident</h2>
  <div class="grid" id="types"></div>
  <p id="tip"></p>
  <input id="where" placeholder="Incident location">
  <textarea id="detail" placeholder="What happened?"></textarea>
  <label><input type="checkbox" id="high"> High priority</label><br>
  <label><input type="checkbox" id="here"> I am at the scene (attach my GPS)</label>
  <button class="btn" id="send">Submit report</button>
  <p id="note" role="status"></p>
</section>
</div>
<section>
  <h2>Responder dashboard</h2>
  <div class="stats"><div><b id="s0">0</b>New</div><div><b id="s1">0</b>Dispatched</div><div><b id="s2">0</b>Resolved</div></div>
  <div id="list"></div>
</section>
</main>
<script>
const $ = id => document.getElementById(id);
let gps = "";
const TYPES = [
  ["Accident", "accident", "M3 16v-5l3-5h12l3 5v5H3zM6 16v3M18 16v3M3 11h18"],
  ["Fire", "fire", "M12 2c1 5 7 7 7 13a7 7 0 0 1-14 0c0-4 3-5 3-8 2 1 3 3 3 5 2-2 2-6 1-10z"],
  ["Theft or snatching", "theft", "M6 10h12v11H6zM8 10V7a4 4 0 0 1 8 0v3"],
  ["Medical", "medical", "M9 3h6v6h6v6h-6v6H9v-6H3V9h6z"],
  ["Open manhole", "manhole", "M12 3 22 20H2zM12 9v5M12 17v.5"],
  ["Live wire", "wire", "M13 2 4 14h7l-1 8 10-13h-7z"]];
$("types").innerHTML = TYPES.map(([name, key, icon], i) =>
  `<label class="tile"><input type="radio" name="type" value="${name}" ${i ? "" : "checked"}><span style="background-image:linear-gradient(rgba(8,12,40,.35),rgba(8,12,40,.8)),url(/static/${key}.jpg);position:relative;overflow:hidden;z-index:0"><video src="/static/${key}.mp4" autoplay muted loop playsinline onerror="this.remove()" style="position:absolute;inset:0;width:100%;height:100%;object-fit:cover;z-index:-1;opacity:.6"></video><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="1.8"><path d="${icon}"/></svg><br>${name}</span></label>`).join("");

const sosVid = $("sos-vid");
if (sosVid) {
  sosVid.play().catch(() => {});
}

const TIPS = {
  "Accident": "Call 1122. Do not move the injured unless there is danger. Press firmly on bleeding with a clean cloth.",
  "Fire": "Get out and stay low under smoke. Do not use lifts. Call 16.",
  "Theft or snatching": "Do not resist. Get to a safe place, note details and call 15.",
  "Medical": "Call 1122 or 115. Check breathing and follow the operator's instructions.",
  "Open manhole": "Keep people away and place a visible warning. Do not climb inside.",
  "Live wire": "Stay at least 10 metres away. Do not touch anyone in contact with it. Get the power cut."};
const showTip = () => $("tip").textContent = "What to do now: " + TIPS[document.querySelector("[name=type]:checked").value];
$("types").onchange = showTip;
showTip();

let audio;
$("siren").onclick = () => {
  if (audio) { audio.close(); audio = null; $("siren").textContent = "Start siren"; return; }
  audio = new AudioContext();
  const tone = audio.createOscillator(), wave = audio.createOscillator(), depth = audio.createGain();
  tone.frequency.value = 900; wave.frequency.value = 1.5; depth.gain.value = 350;
  wave.connect(depth).connect(tone.frequency);
  tone.connect(audio.destination);
  tone.start(); wave.start();
  $("siren").textContent = "Stop siren";
};

const locate = () => new Promise(done => navigator.geolocation.getCurrentPosition(
  p => done("https://maps.google.com/?q=" + p.coords.latitude + "," + p.coords.longitude), () => done(""), {timeout: 8000}));

function link() {
  const n = $("phone").value.replace(/\\D/g, "").replace(/^0/, "92");
  const p = $("place").value.trim();
  const text = "EMERGENCY! I need help." + (p ? " Location: " + p + "." : "") + (gps ? " Map: " + gps : "");
  $("wa").href = "https://wa.me/" + n + "?text=" + encodeURIComponent(text);
}
$("phone").oninput = $("place").oninput = link;
link();

$("sos").onclick = () => {
  $("status").textContent = "Finding your location...";
  navigator.geolocation.getCurrentPosition(pos => {
    gps = "https://maps.google.com/?q=" + pos.coords.latitude + "," + pos.coords.longitude;
    link();
    $("status").textContent = "Location added. Now press Send on WhatsApp.";
  }, () => $("status").textContent = "Location not found. Type it, then send on WhatsApp.", {timeout: 8000});
};

const post = (url, data) => fetch(url, {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(data)});

async function load() {
  const rows = await (await fetch("/api/reports")).json();
  ["New", "Team dispatched", "Resolved"].forEach((s, i) => $("s" + i).textContent = rows.filter(r => r.status === s).length);
  $("list").replaceChildren(...rows.map(r => {
    const d = document.createElement("div");
    d.className = "item " + r.level;
    d.textContent = [r.type + " at " + r.place, r.detail, r.time, "Status: " + r.status].filter(Boolean).join(" | ");
    if (r.map) {
      const a = document.createElement("a");
      a.href = r.map; a.target = "_blank"; a.textContent = " Open map";
      d.append(a);
    }
    if (r.status !== "Resolved") {
      const b = document.createElement("button");
      b.className = "btn";
      b.textContent = r.status === "New" ? "Dispatch team" : "Mark resolved";
      b.onclick = async () => { await post("/api/reports/" + r.id + "/next", {}); load(); };
      d.append(b);
    }
    return d;
  }));
  if (!rows.length) $("list").textContent = "No reports yet.";
}

$("send").onclick = async () => {
  const map = $("here").checked ? await locate() : "";
  const res = await post("/api/reports", {map,type: document.querySelector("[name=type]:checked").value,
    level: $("high").checked ? "High" : "Normal", place: $("where").value, detail: $("detail").value});
  $("note").textContent = res.ok ? "Report saved." : "Please enter the incident location.";
  if (res.ok) { $("where").value = $("detail").value = ""; $("high").checked = $("here").checked = false; load(); }
};

load();
setInterval(load, 5000);
</script>
</body>
</html>""".replace("SKYLINE", skyline())


@app.get("/")
def home():
    return PAGE


@app.get("/api/reports")
def list_reports():
    return jsonify(query("SELECT * FROM reports ORDER BY level = 'High' DESC, id DESC"))


@app.post("/api/reports")
def add_report():
    data = request.get_json()
    place = str(data.get("place", "")).strip()
    if not place:
        return jsonify(error="Location required"), 400
    link = str(data.get("map", ""))
    if not link.startswith("https://maps.google.com/?q="):
        link = ""
    query("INSERT INTO reports (type, level, place, detail, time, status, map) VALUES (?,?,?,?,?,?,?)",
          (str(data.get("type", "")), str(data.get("level", "Normal")), place,
           str(data.get("detail", "")).strip(), datetime.now().strftime("%d %b %Y, %I:%M %p"), "New", link))
    return jsonify(ok=True), 201


@app.post("/api/reports/<int:report_id>/next")
def advance(report_id):
    request.get_json()
    for row in query("SELECT status FROM reports WHERE id = ?", (report_id,)):
        if row["status"] in NEXT_STATUS:
            query("UPDATE reports SET status = ? WHERE id = ?", (NEXT_STATUS[row["status"]], report_id))
    return jsonify(ok=True)


if __name__ == "__main__":
    app.run(port=5000)