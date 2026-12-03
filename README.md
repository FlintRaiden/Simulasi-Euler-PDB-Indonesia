# Simulasi Dinamika Pertumbuhan Ekonomi Indonesia (Metode Euler + Streamlit)

TA-09 Pemodelan dan Simulasi. Simulator interaktif yang membandingkan pertumbuhan PDB tahunan Indonesia (data historis) dengan hasil Metode Euler.

## Studi kasus
- **Data:** `world_gdp_data.csv` (Kaggle), indikator *Annual GDP growth (percent change)*, 1980-2024, format wide. Hanya baris Indonesia yang dipakai.
- **Model (PDB orde satu, konvergensi):** `dg/dt = -r (g - g_eq)`
  - `g`: pertumbuhan PDB tahunan (%), `g_eq`: pertumbuhan acuan jangka panjang (%), `r`: laju penyesuaian per tahun.
- **Metode:** Euler murni `y[n+1] = y[n] + h * f(t[n], y[n])`, tanpa `solve_ivp`/`odeint`.
- **Evaluasi:** Mean Squared Error (MSE) antara data asli dan simulasi, dihitung ulang setiap slider berubah.
- **Default:** rentang 1999-2024, `y0 = g(1999) = 0.8%`, `r = 0.81`, `g_eq = 4.99` (hasil regresi di notebook, MSE ~ 2.61).

## Struktur proyek
```
notebook_simulasi.ipynb   # data -> estimasi parameter -> Euler -> evaluasi
app.py                    # aplikasi Streamlit (deliverable tugas)
world_gdp_data.csv        # dataset
requirements.txt          # dependensi Streamlit
README.md
vercel/                   # versi Flask untuk hosting di Vercel
  api/index.py            #   Euler murni + endpoint /api/simulate + halaman web
  vercel.json
  requirements.txt        #   hanya flask
  world_gdp_data.csv
```

## Cara menjalankan
```bash
pip install -r requirements.txt
streamlit run app.py
```
Notebook: buka `notebook_simulasi.ipynb` di Jupyter/Colab (unggah `world_gdp_data.csv` ke folder yang sama), lalu Run All.

## Catatan
- Euler stabil jika `r * h < 2`; aplikasi menampilkan peringatan jika dilanggar.
- Tahun akhir di atas 2024 menghasilkan prediksi; MSE hanya dihitung pada tahun yang punya data.
- Guncangan 1998 dan 2020 tidak bisa ditiru model mulus ini. Pada default, tahun 2020 saja menyumbang sekitar 74% total galat kuadrat.
- Parameter default dicocokkan untuk `h = 1` (data tahunan); mengecilkan `h` tidak otomatis menurunkan MSE.

## Deploy

### 1. Push ke GitHub
```bash
git init
git add .
git commit -m "TA-09: simulasi Euler PDB Indonesia"
git branch -M main
git remote add origin https://github.com/<username>/<nama-repo>.git
git push -u origin main
```

### 2. Hosting di Vercel (versi Flask)
Streamlit tidak bisa berjalan di Vercel (serverless, tanpa proses/WebSocket yang terus hidup), jadi Vercel memakai folder `vercel/`.
1. Vercel Dashboard -> **Add New Project** -> import repo GitHub.
2. Pada **Root Directory**, pilih **`vercel`** (penting; kalau tidak, Vercel akan mencoba memasang Streamlit dari `requirements.txt` di root).
3. Framework Preset: *Other*. Klik **Deploy**.
4. Uji endpoint: `https://<proyek>.vercel.app/api/simulate`.

Versi ini punya slider (tahun awal/akhir, r, g_eq, h), grafik data vs simulasi, dan MSE real-time, dengan logika Euler yang sama dengan `app.py`.

### 3. (Opsional) Hosting aplikasi Streamlit asli
Gunakan [Streamlit Community Cloud](https://share.streamlit.io): hubungkan repo yang sama, file utama `app.py`.
