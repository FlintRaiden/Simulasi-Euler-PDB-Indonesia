"""Versi web (Flask) untuk Vercel: simulasi Euler dinamika pertumbuhan PDB Indonesia.

Model: dg/dt = -r * (g - g_eq). Euler murni, tanpa solver PDB, tanpa numpy/pandas
(supaya bundle serverless kecil).
"""
import csv
import os

from flask import Flask, jsonify, request

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_PATH = os.path.join(BASE, "world_gdp_data.csv")
NEGARA = "Indonesia"
MAX_LANGKAH = 20000

app = Flask(__name__)


def muat_data():
    with open(CSV_PATH, encoding="latin1", newline="") as f:
        for baris in csv.DictReader(f):
            if baris["country_name"] == NEGARA:
                return {
                    int(k): float(v)
                    for k, v in baris.items()
                    if k.isdigit() and v.strip() != ""
                }
    raise RuntimeError("Data Indonesia tidak ditemukan")


DATA = muat_data()
TH_MIN, TH_MAX = min(DATA), max(DATA)


def model_konvergensi(t, g, r, g_eq):
    return -r * (g - g_eq)


def euler(f, t0, y0, h, durasi, params):
    """Metode Euler murni: y[n+1] = y[n] + h * f(t[n], y[n])."""
    n = int(round(durasi / h))
    t, y = [t0], [y0]
    for i in range(n):
        y.append(y[i] + h * f(t[i], y[i], *params))
        t.append(t0 + h * (i + 1))
    return t, y


def interp(x, xs, ys):
    """Interpolasi linear (xs menaik)."""
    for i in range(len(xs) - 1):
        if xs[i] <= x <= xs[i + 1]:
            w = (x - xs[i]) / (xs[i + 1] - xs[i])
            return ys[i] + w * (ys[i + 1] - ys[i])
    return ys[-1]


def hitung_mse(t, y):
    tahun = [th for th in sorted(DATA) if t[0] <= th <= t[-1]]
    if not tahun:
        return None, 0
    se = [(DATA[th] - interp(th, t, y)) ** 2 for th in tahun]
    return sum(se) / len(se), len(tahun)


def angka(nama, default, lo, hi):
    try:
        v = float(request.args.get(nama, default))
    except ValueError:
        v = default
    return max(lo, min(hi, v))


@app.route("/api/simulate")
def simulate():
    t0 = int(angka("t0", 1999, TH_MIN, TH_MAX - 1))
    t_akhir = int(angka("t_akhir", TH_MAX, t0 + 1, 2040))
    r = angka("r", 0.81, 0.01, 2.5)
    g_eq = angka("g_eq", 4.99, 0.0, 10.0)
    h = angka("h", 1.0, 0.05, 5.0)
    if (t_akhir - t0) / h > MAX_LANGKAH:
        h = (t_akhir - t0) / MAX_LANGKAH

    y0 = DATA[t0]
    t, y = euler(model_konvergensi, t0, y0, h, t_akhir - t0, (r, g_eq))
    mse, n = hitung_mse(t, y)
    return jsonify(
        y0=y0, mse=mse, n=n, r_kali_h=r * h, stabil=r * h <= 2,
        data={"x": sorted(DATA), "y": [DATA[k] for k in sorted(DATA)]},
        sim={"x": t, "y": y},
    )


HTML = """<!doctype html>
<html lang="id"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Simulasi PDB Indonesia - Metode Euler</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#f6f7f9;color:#1a1d21}
main{max-width:1000px;margin:0 auto;padding:20px}
h1{font-size:1.4rem;margin:0 0 4px}.sub{color:#5b6470;margin:0 0 16px;font-size:.9rem}
.grid{display:grid;grid-template-columns:280px 1fr;gap:16px}
@media(max-width:760px){.grid{grid-template-columns:1fr}}
.card{background:#fff;border-radius:10px;padding:16px;box-shadow:0 1px 3px rgba(0,0,0,.08)}
label{display:block;font-size:.85rem;margin-top:12px}label b{float:right}
input[type=range]{width:100%}
.metrics{display:flex;gap:12px;margin-bottom:12px}
.m{flex:1;background:#eef2f7;border-radius:8px;padding:10px}.m span{font-size:.75rem;color:#5b6470}
.m div{font-size:1.4rem;font-weight:600}
#warn{color:#b3261e;font-size:.85rem;min-height:1.2em}
</style></head><body><main>
<h1>Simulasi Dinamika Pertumbuhan Ekonomi Indonesia (Metode Euler)</h1>
<p class="sub">Model: dg/dt = -r (g - g_eq) &middot; Data: Annual GDP growth (percent change)</p>
<div class="grid">
<div class="card">
 <label>Tahun awal <b id="v_t0"></b></label><input id="t0" type="range" min="1980" max="2023" step="1" value="1999">
 <label>Tahun akhir (&gt;2024 = prediksi) <b id="v_t_akhir"></b></label><input id="t_akhir" type="range" min="1981" max="2040" step="1" value="2024">
 <label>Laju penyesuaian r <b id="v_r"></b></label><input id="r" type="range" min="0.01" max="2.5" step="0.01" value="0.81">
 <label>Pertumbuhan acuan g_eq (%) <b id="v_g_eq"></b></label><input id="g_eq" type="range" min="0" max="10" step="0.01" value="4.99">
 <label>Step size h (tahun) <b id="v_h"></b></label><input id="h" type="range" min="0.1" max="2" step="0.05" value="1">
 <p id="warn"></p>
</div>
<div class="card">
 <div class="metrics">
  <div class="m"><span>MSE (data vs simulasi)</span><div id="mse">-</div></div>
  <div class="m"><span>Nilai awal y0</span><div id="y0">-</div></div>
  <div class="m"><span>Titik dibandingkan</span><div id="n">-</div></div>
 </div>
 <canvas id="chart" height="260"></canvas>
</div></div></main>
<script>
const ids=["t0","t_akhir","r","g_eq","h"];
const chart=new Chart(document.getElementById("chart"),{type:"scatter",data:{datasets:[
 {label:"Data Asli",data:[],showLine:true,borderColor:"#1f77b4",backgroundColor:"#1f77b4",pointRadius:3},
 {label:"Simulasi Euler",data:[],showLine:true,borderColor:"#d62728",backgroundColor:"#d62728",borderDash:[6,4],pointRadius:2}]},
 options:{animation:false,scales:{x:{title:{display:true,text:"Tahun"},ticks:{callback:v=>String(v)}},y:{title:{display:true,text:"Pertumbuhan PDB tahunan (%)"}}}}});
let timer;
function params(){const p=new URLSearchParams();ids.forEach(i=>{const v=document.getElementById(i).value;document.getElementById("v_"+i).textContent=v;p.set(i,v)});return p}
async function update(){
 const p=params();
 if(+p.get("t_akhir")<=+p.get("t0")){document.getElementById("warn").textContent="Tahun akhir harus lebih besar dari tahun awal.";return}
 const d=await (await fetch("/api/simulate?"+p)).json();
 chart.data.datasets[0].data=d.data.x.map((x,i)=>({x,y:d.data.y[i]}));
 chart.data.datasets[1].data=d.sim.x.map((x,i)=>({x,y:d.sim.y[i]}));
 chart.update();
 document.getElementById("mse").textContent=d.mse===null?"-":d.mse.toFixed(4);
 document.getElementById("y0").textContent=d.y0.toFixed(2)+"%";
 document.getElementById("n").textContent=d.n;
 document.getElementById("warn").textContent=d.stabil?"":"r\u00b7h = "+d.r_kali_h.toFixed(2)+" > 2: Euler tidak stabil, hasil membesar/berosilasi.";
}
ids.forEach(i=>document.getElementById(i).addEventListener("input",()=>{clearTimeout(timer);timer=setTimeout(update,60)}));
update();
</script></body></html>"""


@app.route("/")
def index():
    return HTML
