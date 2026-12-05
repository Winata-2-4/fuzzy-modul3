"""
utils.py
Fungsi bantu: pemuatan dataset, penjelasan hasil, pembuatan grafik (Matplotlib),
serta token desain dan gaya antarmuka Streamlit.
Tidak berisi logika fuzzy (ada di fuzzy_model.py).
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import fuzzy_model as fm

BASE = Path(__file__).resolve().parent
DATASET = BASE / "data" / "dataset.csv"

# ------------------------------------------------------------------ Palet & Token Desain
NAVY = "#14213D"
PRIMARY_BLUE = "#2563EB"
SOFT_BLUE = "#EFF6FF"
BG_PAGE = "#F8FAFC"
TEXT_PRIMARY = "#1E293B"
TEXT_SECONDARY = "#64748B"
BORDER = "#E2E8F0"
ABU = TEXT_SECONDARY

WARNA_KEPUTUSAN = {
    "Layak": "#16A34A",
    "Dipertimbangkan": "#D97706",
    "Tidak Layak": "#C83E4D",
}

STATUS_STYLE = {
    "Layak": {
        "color": "#15803D",
        "bg": "#ECFDF5",
        "border": "#A7F3D0",
        "accent": "#16A34A",
    },
    "Dipertimbangkan": {
        "color": "#B45309",
        "bg": "#FFFBEB",
        "border": "#FDE68A",
        "accent": "#D97706",
    },
    "Tidak Layak": {
        "color": "#B91C1C",
        "bg": "#FEF2F2",
        "border": "#FECACA",
        "accent": "#C83E4D",
    },
    "TIDAK DAPAT DIREKOMENDASIKAN": {
        "color": "#475569",
        "bg": "#F1F5F9",
        "border": "#CBD5E1",
        "accent": "#64748B",
    },
}

WARNA_HIMPUNAN = ["#64748B", "#2563EB", "#14213D"]
WARNA_ATURAN_AKTIF = ["#2563EB", "#0284C7", "#14213D", "#D97706", "#16A34A", "#64748B"]


# ------------------------------------------------------------------ dataset dan pengujian
def muat_dataset(path=DATASET):
    return pd.read_csv(path)


def jalankan_pengujian(df=None):
    """Jalankan model pada seluruh kasus uji; kembalikan (DataFrame ringkas, daftar hasil inferensi)."""
    df = muat_dataset() if df is None else df
    baris, detail = [], []
    for _, r in df.iterrows():
        h = fm.inferensi(r["nilai"], r["penghasilan"], int(r["tanggungan"]))
        detail.append(h)
        aktif = ", ".join(x["id"] for x in h["aktif"])
        lulus = h["rekomendasi"] == r["ekspektasi"]
        baris.append({
            "No": int(r["id"]), "Skenario": r["skenario"], "Nilai": r["nilai"],
            "Penghasilan (juta)": r["penghasilan"], "Tanggungan": int(r["tanggungan"]),
            "Aturan aktif": aktif, "Skor": round(h["skor"], 2), "Kategori": h["rekomendasi"],
            "Ekspektasi": r["ekspektasi"], "Status": "Pass" if lulus else "Fail"})
    return pd.DataFrame(baris), detail


# ------------------------------------------------------------------ penjelasan hasil
def penjelasan_hasil(h):
    """Penjelasan bahasa sederhana yang dibentuk dari hasil inferensi nyata."""
    n, p, t = h["input"]
    der = h["derajat"]
    dom = {k: max(v, key=v.get) for k, v in der.items()}
    skor = h["skor"]
    kat = h["rekomendasi"]
    al = {k: v for k, v in h["alpha_label"].items() if v > 0}
    teks = [
        f"Nilai akademik {n:g} paling sesuai dengan kategori **{dom['Nilai']}**, "
        f"penghasilan orang tua Rp{p:g} juta paling sesuai **{dom['Penghasilan']}**, "
        f"dan {int(float(t))} tanggungan paling sesuai **{dom['Tanggungan']}**."
    ]
    if al:
        urut = sorted(al.items(), key=lambda kv: -kv[1])
        teks.append(
            "Aturan yang aktif mendukung: "
            + "; ".join(f"**{k}** (kekuatan {v:.2f})" for k, v in urut)
            + "."
        )
    teks.append(
        f"Setelah defuzzifikasi (centroid), skor kelayakan adalah **{skor:.2f}** dari 100, "
        f"sehingga rekomendasinya **{kat}**."
    )
    if len(al) > 1:
        teks.append(
            "Beberapa kategori aktif bersamaan karena input berada di daerah peralihan antarhimpunan; "
            "skor merupakan kompromi di antara kategori tersebut."
        )
    jarak = min(abs(skor - fm.AMBANG_BAWAH), abs(skor - fm.AMBANG_ATAS))
    if jarak < 3:
        teks.append(
            f"Skor dekat dengan batas kategori ({fm.AMBANG_BAWAH:g} atau {fm.AMBANG_ATAS:g}); "
            "perubahan kecil pada input dapat mengubah kategori."
        )
    teks.append("Ini adalah rekomendasi prototipe akademik, bukan keputusan resmi pemberian beasiswa.")
    return teks


def analisis_kasus(h):
    """Analisis singkat satu kasus uji untuk tabel pengujian."""
    al = {k: v for k, v in h["alpha_label"].items() if v > 0}
    kunci = ", ".join(f"{k} (α={v:.2f})" for k, v in sorted(al.items(), key=lambda kv: -kv[1]))
    return (
        f"{len(h['aktif'])} aturan aktif; himpunan output aktif: {kunci}. "
        f"Skor centroid {h['skor']:.2f} → {h['rekomendasi']}."
    )


# ------------------------------------------------------------------ grafik (Matplotlib Modern)
def _gaya(ax, ylim=(-0.04, 1.12)):
    ax.set_facecolor("#FFFFFF")
    ax.grid(True, linestyle="--", linewidth=0.7, color=BORDER, alpha=0.85)
    ax.set_axisbelow(True)
    if ylim is not None:
        ax.set_ylim(*ylim)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=8.5, length=3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom", "left"):
        ax.spines[s].set_color("#CBD5E1")
        ax.spines[s].set_linewidth(0.85)


def fig_fungsi_keanggotaan(x_input=None):
    """Grafik 4 panel fungsi keanggotaan; x_input (dict) menandai nilai input pengguna."""
    fig, ax = plt.subplots(2, 2, figsize=(11.5, 6.8), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")

    for a, (nama, v) in zip(ax.flat[:3], fm.VARIABEL.items()):
        lo, hi = v["domain"]
        x = np.linspace(lo, hi, 1001)
        for (lbl, spec), c in zip(v["himpunan"].items(), WARNA_HIMPUNAN):
            y = fm.kurva(spec, x)
            a.plot(x, y, color=c, lw=2.1, label=lbl)
            a.fill_between(x, 0, y, color=c, alpha=0.06)
        if x_input is not None:
            xv = float(x_input[nama])
            a.axvline(xv, color=PRIMARY_BLUE, ls="--", lw=1.4, zorder=4)
            for (lbl, spec), c in zip(v["himpunan"].items(), WARNA_HIMPUNAN):
                yv = fm.derajat(spec, xv)
                if yv > 0:
                    a.scatter([xv], [yv], color=c, edgecolor="#FFFFFF", s=48, zorder=5, lw=1.2)
            a.text(
                xv, 1.03, f" {xv:g}",
                color=NAVY, fontsize=8, fontweight="bold",
                ha="left" if xv < (lo + hi) * 0.75 else "right", va="bottom",
            )
        a.set_title(f"{nama} ({v['satuan']})", fontsize=10.5, fontweight="bold", color=NAVY, pad=8, loc="left")
        a.set_ylabel("Derajat (μ)", fontsize=8.5, color=TEXT_SECONDARY)
        a.legend(fontsize=8, frameon=True, facecolor="#FFFFFF", edgecolor=BORDER, loc="upper right")
        _gaya(a)

    a = ax.flat[3]
    out_colors = [WARNA_KEPUTUSAN["Tidak Layak"], WARNA_KEPUTUSAN["Dipertimbangkan"], WARNA_KEPUTUSAN["Layak"]]
    for (lbl, spec), c in zip(fm.OUTPUT["himpunan"].items(), out_colors):
        y = fm.kurva(spec, fm.Z)
        a.plot(fm.Z, y, color=c, lw=2.1, label=lbl)
        a.fill_between(fm.Z, 0, y, color=c, alpha=0.07)
    for b in (fm.AMBANG_BAWAH, fm.AMBANG_ATAS):
        a.axvline(b, color=TEXT_SECONDARY, ls=":", lw=1.2)
        a.text(b, 1.02, f"{b:g}", color=TEXT_SECONDARY, fontsize=7.5, ha="center", va="bottom")
    a.set_title("Output: Skor Kelayakan (0–100)", fontsize=10.5, fontweight="bold", color=NAVY, pad=8, loc="left")
    a.set_ylabel("Derajat (μ)", fontsize=8.5, color=TEXT_SECONDARY)
    a.legend(fontsize=8, frameon=True, facecolor="#FFFFFF", edgecolor=BORDER, loc="upper right")
    _gaya(a)

    fig.tight_layout(pad=1.6)
    return fig


def fig_inferensi(h):
    """Tiga panel: himpunan output, implikasi MIN aturan aktif, agregasi MAX dan centroid."""
    fig, ax = plt.subplots(1, 3, figsize=(13.5, 4.1), dpi=140, sharey=True)
    fig.patch.set_facecolor("#FFFFFF")

    out_colors = [WARNA_KEPUTUSAN["Tidak Layak"], WARNA_KEPUTUSAN["Dipertimbangkan"], WARNA_KEPUTUSAN["Layak"]]
    for (lbl, spec), c in zip(fm.OUTPUT["himpunan"].items(), out_colors):
        y = fm.kurva(spec, fm.Z)
        ax[0].plot(fm.Z, y, color=c, lw=2, label=lbl)
        ax[0].fill_between(fm.Z, 0, y, color=c, alpha=0.07)
    ax[0].set_title("(a) Himpunan Output", fontsize=10, fontweight="bold", color=NAVY, loc="left", pad=8)

    for idx, (rid, lbl, a_val, p) in enumerate(h["potongan"]):
        c = WARNA_ATURAN_AKTIF[idx % len(WARNA_ATURAN_AKTIF)]
        ax[1].fill_between(fm.Z, 0, p, color=c, alpha=0.18, label=f"{rid} · {lbl} (α={a_val:.2f})")
        ax[1].plot(fm.Z, p, color=c, lw=1.4)
    ax[1].set_title("(b) Implikasi MIN Aturan Aktif", fontsize=10, fontweight="bold", color=NAVY, loc="left", pad=8)

    ax[2].fill_between(fm.Z, 0, h["agregat"], color=PRIMARY_BLUE, alpha=0.22)
    ax[2].plot(fm.Z, h["agregat"], color=PRIMARY_BLUE, lw=2.2, label="Agregasi MAX")
    if h["skor"] is not None:
        ax[2].axvline(h["skor"], color=NAVY, lw=2.0, ls="--", label=f"Centroid = {h['skor']:.2f}")
        ax[2].scatter([h["skor"]], [0], color=NAVY, s=45, zorder=5)
    ax[2].set_title("(c) Agregasi MAX & Centroid", fontsize=10, fontweight="bold", color=NAVY, loc="left", pad=8)

    for a in ax:
        a.set_xlabel("Skor Kelayakan (0–100)", fontsize=8.5, color=TEXT_SECONDARY)
        a.legend(fontsize=7.2, frameon=True, facecolor="#FFFFFF", edgecolor=BORDER, loc="upper left")
        _gaya(a)
    ax[0].set_ylabel("Derajat Keanggotaan (μ)", fontsize=8.5, color=TEXT_SECONDARY)

    fig.tight_layout(pad=1.4)
    return fig


def fig_skor_pengujian(tabel):
    fig, ax = plt.subplots(figsize=(10.5, 4.2), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    labels = [f"U{i}" for i in tabel["No"]]
    colors = [WARNA_KEPUTUSAN[k] for k in tabel["Kategori"]]
    bars = ax.bar(labels, tabel["Skor"], color=colors, width=0.58, zorder=3, edgecolor="none")

    for bar, val in zip(bars, tabel["Skor"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            val + 1.8,
            f"{val:.2f}",
            ha="center",
            va="bottom",
            fontsize=8,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )

    for b, lbl in ((fm.AMBANG_BAWAH, "Batas Pertimbangan (37,5)"), (fm.AMBANG_ATAS, "Batas Layak (65,0)")):
        ax.axhline(b, color=TEXT_SECONDARY, ls="--", lw=1.1, zorder=2)
        ax.text(
            len(labels) - 0.45,
            b + 1.4,
            lbl,
            ha="right",
            va="bottom",
            fontsize=7.8,
            color=TEXT_SECONDARY,
        )

    from matplotlib.patches import Patch
    handles = [Patch(facecolor=WARNA_KEPUTUSAN[k], label=k) for k in ("Tidak Layak", "Dipertimbangkan", "Layak")]
    ax.legend(handles=handles, frameon=True, facecolor="#FFFFFF", edgecolor=BORDER, fontsize=8.5, ncol=3, loc="upper left")

    ax.set_ylim(0, 106)
    ax.set_ylabel("Skor Centroid (0–100)", fontsize=9, color=TEXT_SECONDARY)
    ax.set_title("Distribusi Skor Kelayakan per Kasus Uji (U1–U12)", fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax.grid(axis="y", ls="--", lw=0.7, color=BORDER, alpha=0.9)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=8.5, length=3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom", "left"):
        ax.spines[s].set_color("#CBD5E1")
    fig.tight_layout(pad=1.2)
    return fig


def fig_sensitivitas(variabel, baris, dasar):
    x = [b[variabel] for b in baris]
    y = [b["Skor"] for b in baris]
    fig, ax = plt.subplots(figsize=(9.5, 4.3), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    ax.axhspan(0, fm.AMBANG_BAWAH, color=WARNA_KEPUTUSAN["Tidak Layak"], alpha=0.06)
    ax.axhspan(fm.AMBANG_BAWAH, fm.AMBANG_ATAS, color=WARNA_KEPUTUSAN["Dipertimbangkan"], alpha=0.07)
    ax.axhspan(fm.AMBANG_ATAS, 100, color=WARNA_KEPUTUSAN["Layak"], alpha=0.06)

    for b, lbl in ((fm.AMBANG_BAWAH, "37,5"), (fm.AMBANG_ATAS, "65,0")):
        ax.axhline(b, color=TEXT_SECONDARY, ls=":", lw=1.1)
        ax.text(x[-1], b + 1.2, f"Ambang {lbl}", ha="right", va="bottom", fontsize=7.5, color=TEXT_SECONDARY)

    marker = "o" if variabel == "Tanggungan" else None
    ax.plot(x, y, color=PRIMARY_BLUE, lw=2.4, marker=marker, markersize=5, label="Kurva Skor Mamdani", zorder=4)

    # Tandai posisi input dasar saat ini
    x_dasar = float(dasar[variabel])
    skor_dasar = fm.inferensi(dasar["Nilai"], dasar["Penghasilan"], dasar["Tanggungan"])["skor"]
    if skor_dasar is not None:
        ax.scatter([x_dasar], [skor_dasar], color=NAVY, edgecolor="#FFFFFF", s=70, zorder=5, lw=1.5,
                   label=f"Titik Dasar ({x_dasar:g} → {skor_dasar:.2f})")

    ax.set_ylim(0, 100)
    ax.set_xlim(min(x), max(x))
    ax.set_xlabel(f"{variabel} ({fm.VARIABEL[variabel]['satuan']})", fontsize=9, color=TEXT_SECONDARY)
    ax.set_ylabel("Skor Kelayakan (0–100)", fontsize=9, color=TEXT_SECONDARY)
    tetap = ", ".join(f"{k}={v:g}" for k, v in dasar.items() if k != variabel)
    ax.set_title(f"Kurva Sensitivitas terhadap {variabel} (Variabel Tetap: {tetap})",
                 fontsize=10.5, fontweight="bold", color=NAVY, loc="left", pad=10)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor=BORDER, fontsize=8.5, loc="upper left")
    ax.grid(True, ls="--", lw=0.7, color=BORDER, alpha=0.85)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT_SECONDARY, labelsize=8.5, length=3)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("bottom", "left"):
        ax.spines[s].set_color("#CBD5E1")
    fig.tight_layout(pad=1.2)
    return fig


def fig_distribusi_aturan():
    jumlah = pd.Series([r["hasil"] for r in fm.ATURAN]).value_counts()
    urut = ["Tidak Layak", "Dipertimbangkan", "Layak"]
    vals = [int(jumlah.get(k, 0)) for k in urut]
    total = sum(vals)

    fig, ax = plt.subplots(figsize=(5.6, 3.4), dpi=140)
    fig.patch.set_facecolor("#FFFFFF")
    ax.set_facecolor("#FFFFFF")

    bars = ax.barh(urut, vals, color=[WARNA_KEPUTUSAN[k] for k in urut], height=0.52, zorder=3)
    for bar, v in zip(bars, vals):
        pct = (v / total * 100) if total else 0
        ax.text(
            v + 0.35,
            bar.get_y() + bar.get_height() / 2,
            f"{v} aturan ({pct:.1f}%)",
            va="center",
            ha="left",
            fontsize=8.5,
            fontweight="bold",
            color=TEXT_PRIMARY,
        )

    ax.set_xlim(0, max(vals) + 6.2)
    ax.set_xlabel("Jumlah Aturan IF-THEN", fontsize=8.5, color=TEXT_SECONDARY)
    ax.grid(axis="x", ls="--", lw=0.7, color=BORDER, alpha=0.85)
    ax.set_axisbelow(True)
    ax.tick_params(colors=TEXT_PRIMARY, labelsize=8.8, length=0)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color("#CBD5E1")
    fig.tight_layout(pad=1.0)
    return fig


# ------------------------------------------------------------------ gaya halaman (Modern Academic SaaS)
CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

:root {{
    --navy: {NAVY};
    --blue: {PRIMARY_BLUE};
    --soft-blue: {SOFT_BLUE};
    --bg: {BG_PAGE};
    --text-primary: {TEXT_PRIMARY};
    --text-secondary: {TEXT_SECONDARY};
    --border: {BORDER};
}}

.stApp {{
    background-color: var(--bg);
    color: var(--text-primary);
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}}

.stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp select,
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stMarkdown, [data-testid="stText"] {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
}}

[data-testid="stHeader"] {{
    background: transparent !important;
}}

[data-testid="stToolbar"] {{
    right: 1rem;
}}

.block-container {{
    padding-top: 3.85rem !important;
    padding-bottom: 3.5rem !important;
    max-width: 1180px;
}}

/* ---------------- Sidebar ---------------- */
[data-testid="stSidebar"] {{
    background-color: #FFFFFF;
    border-right: 1px solid var(--border);
    min-width: 262px;
    max-width: 262px;
}}

[data-testid="stSidebar"] > div:first-child {{
    padding-top: 1.25rem;
}}

.sidebar-brand {{
    display: flex;
    align-items: center;
    gap: 0.75rem;
    padding: 0.25rem 0.25rem 1rem 0.25rem;
    border-bottom: 1px solid var(--border);
    margin-bottom: 1rem;
}}

.sidebar-brand-title {{
    font-size: 0.92rem;
    font-weight: 700;
    color: var(--navy);
    letter-spacing: -0.01em;
    line-height: 1.2;
}}

.sidebar-brand-sub {{
    font-size: 0.74rem;
    font-weight: 500;
    color: var(--text-secondary);
    margin-top: 2px;
}}

.sidebar-section-label {{
    font-size: 0.68rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: #94A3B8;
    padding: 0 0.35rem;
    margin-bottom: 0.45rem;
}}

[data-testid="stSidebar"] div.stButton > button,
[data-testid="stSidebar"] button[data-testid^="stBaseButton"] {{
    width: 100% !important;
    display: flex !important;
    justify-content: flex-start !important;
    align-items: center !important;
    text-align: left !important;
    gap: 0.55rem !important;
    border-radius: 8px !important;
    padding: 0.56rem 0.85rem !important;
    font-size: 0.88rem !important;
    box-shadow: none !important;
    transition: all 0.15s ease;
    margin-bottom: 0.15rem;
    white-space: nowrap !important;
}}

[data-testid="stSidebar"] button[data-testid^="stBaseButton"] > div {{
    display: flex !important;
    justify-content: flex-start !important;
    width: auto !important;
}}

[data-testid="stSidebar"] div.stButton > button[kind="secondary"] {{
    background-color: transparent !important;
    color: #475569 !important;
    border: 1px solid transparent !important;
    font-weight: 500 !important;
}}

[data-testid="stSidebar"] div.stButton > button[kind="secondary"]:hover {{
    background-color: #F1F5F9 !important;
    color: var(--navy) !important;
}}

[data-testid="stSidebar"] div.stButton > button[kind="primary"] {{
    background-color: var(--soft-blue) !important;
    color: var(--blue) !important;
    border: 1px solid #DBEAFE !important;
    border-left: 3px solid var(--blue) !important;
    font-weight: 600 !important;
}}

.sidebar-footer {{
    background: #F8FAFC;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.85rem 0.95rem;
    margin-top: 1.25rem;
}}

.sidebar-footer-title {{
    font-size: 0.76rem;
    font-weight: 600;
    color: var(--navy);
    margin-bottom: 0.25rem;
}}

.sidebar-footer-text {{
    font-size: 0.74rem;
    color: var(--text-secondary);
    line-height: 1.45;
}}

/* ---------------- Buttons & Inputs ---------------- */
[data-testid="stMain"] div.stButton > button[kind="primary"],
[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button {{
    background-color: var(--blue) !important;
    color: #FFFFFF !important;
    border: 1px solid var(--blue) !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
    padding: 0.55rem 1.1rem !important;
    box-shadow: 0 1px 2px rgba(37, 99, 235, 0.18) !important;
}}

[data-testid="stMain"] div.stButton > button[kind="primary"]:hover,
[data-testid="stMain"] div[data-testid="stFormSubmitButton"] > button:hover {{
    background-color: #1D4ED8 !important;
    border-color: #1D4ED8 !important;
}}

[data-testid="stMain"] div.stDownloadButton > button {{
    background-color: #FFFFFF !important;
    color: var(--navy) !important;
    border: 1px solid var(--border) !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
}}

[data-testid="stMain"] div.stDownloadButton > button:hover {{
    background-color: #F8FAFC !important;
    border-color: #CBD5E1 !important;
}}

/* ---------------- Page Header ---------------- */
.page-header {{
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 1rem;
    padding-bottom: 1.1rem;
    margin-bottom: 1.35rem;
    border-bottom: 1px solid var(--border);
}}

h1.page-title {{
    font-size: 1.65rem !important;
    font-weight: 700 !important;
    color: var(--navy) !important;
    letter-spacing: -0.025em !important;
    line-height: 1.25 !important;
    margin: 0 !important;
    padding: 0 !important;
}}

.page-desc {{
    font-size: 0.93rem;
    color: var(--text-secondary);
    margin: 0.35rem 0 0 0;
    line-height: 1.5;
}}

.header-chip {{
    display: inline-flex;
    align-items: center;
    gap: 0.4rem;
    background: var(--soft-blue);
    color: var(--blue);
    border: 1px solid #DBEAFE;
    font-size: 0.76rem;
    font-weight: 600;
    padding: 0.35rem 0.75rem;
    border-radius: 999px;
    white-space: nowrap;
}}

.section-heading {{
    font-size: 1.05rem;
    font-weight: 600;
    color: var(--navy);
    letter-spacing: -0.01em;
    margin: 1.4rem 0 0.65rem 0;
}}

.section-sub {{
    font-size: 0.85rem;
    color: var(--text-secondary);
    margin: -0.35rem 0 0.85rem 0;
}}

/* ---------------- KPI Summary Cards ---------------- */
.kpi-grid {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.95rem;
    margin-bottom: 1.35rem;
}}

.kpi-card {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1rem 1.1rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    display: flex;
    flex-direction: column;
    gap: 0.55rem;
}}

.kpi-top {{
    display: flex;
    align-items: center;
    justify-content: space-between;
}}

.kpi-label {{
    font-size: 0.78rem;
    font-weight: 600;
    color: var(--text-secondary);
}}

.kpi-icon {{
    width: 32px;
    height: 32px;
    border-radius: 8px;
    background: var(--soft-blue);
    color: var(--blue);
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.kpi-value {{
    font-size: 1.65rem;
    font-weight: 700;
    color: var(--navy);
    line-height: 1.1;
    font-variant-numeric: tabular-nums;
}}

.kpi-foot {{
    font-size: 0.76rem;
    color: var(--text-secondary);
}}

/* ---------------- Cards & Panels ---------------- */
.surface-card {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    margin-bottom: 1rem;
}}

.card-title {{
    font-size: 0.95rem;
    font-weight: 600;
    color: var(--navy);
    margin-bottom: 0.25rem;
}}

.card-subtitle {{
    font-size: 0.82rem;
    color: var(--text-secondary);
    margin-bottom: 0.85rem;
}}

/* ---------------- 6-Step Pipeline ---------------- */
.pipeline-wrap {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 1.15rem 1.25rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
    margin-bottom: 1.35rem;
}}

.pipeline-grid {{
    display: grid;
    grid-template-columns: repeat(6, minmax(0, 1fr));
    gap: 0.65rem;
    margin-top: 0.8rem;
}}

.step-box {{
    background: #F8FAFC;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.75rem 0.7rem;
    position: relative;
}}

.step-num {{
    display: inline-block;
    font-size: 0.68rem;
    font-weight: 700;
    color: var(--blue);
    background: var(--soft-blue);
    padding: 0.12rem 0.45rem;
    border-radius: 999px;
    margin-bottom: 0.4rem;
    font-variant-numeric: tabular-nums;
}}

.step-name {{
    font-size: 0.84rem;
    font-weight: 600;
    color: var(--navy);
    margin-bottom: 0.2rem;
}}

.step-desc {{
    font-size: 0.74rem;
    color: var(--text-secondary);
    line-height: 1.4;
}}

/* ---------------- Badges & Result Hero ---------------- */
.badge-pill {{
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.28rem 0.78rem;
    border-radius: 999px;
    font-size: 0.8rem;
    font-weight: 600;
    line-height: 1.2;
    border: 1px solid transparent;
}}

.result-hero {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 12px;
    padding: 1.35rem 1.45rem;
    box-shadow: 0 1px 3px rgba(15, 23, 42, 0.05);
    margin-bottom: 1rem;
}}

.result-top {{
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    flex-wrap: wrap;
    gap: 1rem;
    margin-bottom: 1rem;
}}

.result-overline {{
    font-size: 0.72rem;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    color: var(--blue);
    margin-bottom: 0.25rem;
}}

.result-name {{
    font-size: 1.18rem;
    font-weight: 700;
    color: var(--navy);
}}

.result-score-wrap {{
    display: flex;
    align-items: baseline;
    gap: 0.45rem;
}}

.result-score {{
    font-size: 2.55rem;
    font-weight: 700;
    color: var(--navy);
    line-height: 1;
    letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
}}

.result-score-max {{
    font-size: 0.95rem;
    font-weight: 500;
    color: var(--text-secondary);
}}

.progress-track {{
    position: relative;
    width: 100%;
    height: 10px;
    background: #E2E8F0;
    border-radius: 999px;
    overflow: visible;
    margin: 0.65rem 0 0.45rem 0;
}}

.progress-fill {{
    height: 100%;
    border-radius: 999px;
    transition: width 0.35s ease;
}}

.progress-marker {{
    position: absolute;
    top: -3px;
    width: 2px;
    height: 16px;
    background: #64748B;
    opacity: 0.65;
}}

.progress-legend {{
    display: flex;
    justify-content: space-between;
    font-size: 0.74rem;
    color: var(--text-secondary);
    font-variant-numeric: tabular-nums;
}}

.input-strip {{
    display: grid;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 0.75rem;
    margin-bottom: 1rem;
}}

.input-pill {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 8px;
    padding: 0.7rem 0.9rem;
}}

.input-pill-label {{
    font-size: 0.73rem;
    color: var(--text-secondary);
    font-weight: 500;
}}

.input-pill-val {{
    font-size: 0.98rem;
    font-weight: 600;
    color: var(--navy);
    margin-top: 0.15rem;
    font-variant-numeric: tabular-nums;
}}

/* ---------------- Banners & Expanders ---------------- */
.status-banner {{
    border-radius: 10px;
    padding: 0.9rem 1.1rem;
    display: flex;
    align-items: flex-start;
    gap: 0.75rem;
    margin: 0.8rem 0 1.1rem 0;
    font-size: 0.88rem;
    line-height: 1.5;
}}

.disclaimer-box {{
    background: #EFF6FF;
    border: 1px solid #BFDBFE;
    border-radius: 10px;
    padding: 0.95rem 1.15rem;
    color: #1E3A8A;
    font-size: 0.86rem;
    line-height: 1.55;
}}

[data-testid="stExpander"] {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}}

[data-testid="stDataFrame"] {{
    border: 1px solid var(--border);
    border-radius: 8px;
    overflow: hidden;
}}

[data-testid="stMetric"] {{
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 10px;
    padding: 0.8rem 1rem;
    box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
}}

/* Responsive adjustments */
@media (max-width: 1024px) {{
    .kpi-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .pipeline-grid {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    .input-strip {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
}}

@media (max-width: 640px) {{
    .kpi-grid {{ grid-template-columns: 1fr; }}
    .pipeline-grid {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    .input-strip {{ grid-template-columns: 1fr; }}
    .page-header {{ flex-direction: column; }}
}}
</style>
"""
