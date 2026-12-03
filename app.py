"""Simulator Digital: Dinamika Pertumbuhan PDB Indonesia dengan Metode Euler.

Model konvergensi (pertumbuhan terbatas):  dg/dt = -r * (g - g_eq)
  g    : pertumbuhan PDB tahunan (%)
  g_eq : pertumbuhan acuan / jangka panjang (%)
  r    : laju penyesuaian per tahun
"""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

DATA_PATH = "world_gdp_data.csv"
NEGARA = "Indonesia"


@st.cache_data
def muat_data():
    df = pd.read_csv(DATA_PATH, encoding="latin1")
    baris = df[df["country_name"] == NEGARA].iloc[0]
    s = baris.drop(["country_name", "indicator_name"]).astype(float).dropna()
    return pd.DataFrame({"Tahun": s.index.astype(int), "Nilai": s.values})


def model_konvergensi(t, g, r, g_eq):
    return -r * (g - g_eq)


def euler(f, t0, y0, h, durasi, params):
    """Metode Euler murni: y[n+1] = y[n] + h * f(t[n], y[n])."""
    n = int(round(durasi / h))
    t = np.zeros(n + 1)
    y = np.zeros(n + 1)
    t[0], y[0] = t0, y0
    for i in range(n):
        y[i + 1] = y[i] + h * f(t[i], y[i], *params)
        t[i + 1] = t0 + h * (i + 1)
    return t, y


def hitung_mse(df, t, y):
    """MSE pada tahun-tahun data yang tercakup simulasi (interpolasi linear jika h != 1)."""
    d = df[(df["Tahun"] >= t[0]) & (df["Tahun"] <= t[-1])]
    if d.empty:
        return None, 0
    y_sim = np.interp(d["Tahun"], t, y)
    return float(np.mean((d["Nilai"].values - y_sim) ** 2)), len(d)


st.set_page_config(page_title="Simulasi PDB Indonesia - Euler", layout="wide")
st.title("Simulasi Dinamika Pertumbuhan Ekonomi Indonesia (Metode Euler)")
st.caption("Model: dg/dt = -r (g - g_eq) | Data: Annual GDP growth (percent change), world_gdp_data.csv")

data = muat_data()
th_min, th_max = int(data["Tahun"].min()), int(data["Tahun"].max())

with st.sidebar:
    st.header("Parameter")
    t0 = st.slider("Tahun awal simulasi", th_min, th_max - 1, 1999)
    t_akhir = st.slider("Tahun akhir simulasi (>2024 = prediksi)", t0 + 1, 2040, th_max)
    r = st.slider("Laju penyesuaian r (per tahun)", 0.01, 2.50, 0.81, 0.01)
    g_eq = st.slider("Pertumbuhan acuan g_eq (%)", 0.0, 10.0, 4.99, 0.01)
    h = st.select_slider("Step size h (tahun)", options=[0.1, 0.25, 0.5, 1.0, 2.0], value=1.0)

y0 = float(data.loc[data["Tahun"] == t0, "Nilai"].iloc[0])
st.write(f"Nilai awal dari data: **y0 = g({t0}) = {y0:.2f}%**")

if r * h > 2:
    st.warning(f"r*h = {r*h:.2f} > 2: Metode Euler tidak stabil, hasil akan membesar/berosilasi.")

t_sim, y_sim = euler(model_konvergensi, t0, y0, h, t_akhir - t0, (r, g_eq))
mse, n_data = hitung_mse(data, t_sim, y_sim)

c1, c2 = st.columns(2)
c1.metric("MSE (data vs simulasi)", f"{mse:.4f}" if mse is not None else "-")
c2.metric("Jumlah titik data dibandingkan", n_data)

fig, ax = plt.subplots(figsize=(10, 4.5))
ax.plot(data["Tahun"], data["Nilai"], "o-", color="tab:blue", label="Data Asli")
ax.plot(t_sim, y_sim, "s--", color="tab:red", markersize=3, label=f"Simulasi Euler (h={h})")
ax.axhline(g_eq, color="gray", linestyle=":", label=f"g_eq = {g_eq:.2f}%")
ax.set_xlabel("Tahun")
ax.set_ylabel("Pertumbuhan PDB tahunan (%)")
ax.legend()
ax.grid(True, alpha=0.3)
st.pyplot(fig)

with st.expander("Tabel hasil simulasi"):
    st.dataframe(pd.DataFrame({"Tahun": t_sim, "g Euler (%)": y_sim}))
