"""
app.py - Antarmuka Streamlit SPK Kelayakan Beasiswa (Fuzzy Mamdani) - Asesmen Modul 3.
Jalankan:  streamlit run app.py
Seluruh perhitungan fuzzy ada di fuzzy_model.py; file ini hanya antarmuka.
"""
import html
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

import fuzzy_model as fm
import utils

LOGO = Path(__file__).resolve().parent / "assets" / "logo.png"

_ST_VER = tuple(int(p) for p in st.__version__.split(".")[:2] if p.isdigit())
_STRETCH = {"width": "stretch"} if _ST_VER >= (1, 50) else {"use_container_width": True}

st.set_page_config(
    page_title="SPK Beasiswa Fuzzy — Dashboard Mamdani",
    page_icon=str(LOGO) if LOGO.exists() else None,
    layout="wide",
    initial_sidebar_state="expanded",
)
st.markdown(utils.CSS, unsafe_allow_html=True)


# ------------------------------------------------------------------ SVG Ikon Ringkas (Lucide-style)
ICONS = {
    "sliders": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="4" y1="21" x2="4" y2="14"/><line x1="4" y1="10" x2="4" y2="3"/>'
        '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
        '<line x1="20" y1="21" x2="20" y2="16"/><line x1="20" y1="12" x2="20" y2="3"/>'
        '<line x1="1" y1="14" x2="7" y2="14"/><line x1="9" y1="8" x2="15" y2="8"/>'
        '<line x1="17" y1="16" x2="23" y2="16"/></svg>'
    ),
    "layers": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<polygon points="12 2 2 7 12 12 22 7 12 2"/>'
        '<polyline points="2 17 12 22 22 17"/>'
        '<polyline points="2 12 12 17 22 12"/></svg>'
    ),
    "clipboard": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<rect x="8" y="2" width="8" height="4" rx="1" ry="1"/>'
        '<path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/>'
        '<path d="m9 14 2 2 4-4"/></svg>'
    ),
    "shield": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>'
        '<path d="m9 12 2 2 4-4"/></svg>'
    ),
    "alert": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<circle cx="12" cy="12" r="10"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>'
    ),
    "percent": (
        '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        '<line x1="19" y1="5" x2="5" y2="19"/>'
        '<circle cx="6.5" cy="6.5" r="2.5"/><circle cx="17.5" cy="17.5" r="2.5"/></svg>'
    ),
    "brand": (
        '<svg width="36" height="36" viewBox="0 0 36 36" fill="none" xmlns="http://www.w3.org/2000/svg">'
        '<rect width="36" height="36" rx="9" fill="#14213D"/>'
        '<path d="M8 23.5H14.5L21 12.5H28" stroke="#60A5FA" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<path d="M8 12.5H15L21.5 23.5H28" stroke="#2563EB" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>'
        '<circle cx="18" cy="18" r="2.6" fill="#FFFFFF"/>'
        '</svg>'
    ),
}


# ------------------------------------------------------------------ cache & helper UI
@st.cache_data
def _pengujian():
    tabel, detail = utils.jalankan_pengujian()
    return tabel, detail


def tampil_fig(fig):
    st.pyplot(fig, **_STRETCH)
    utils.plt.close(fig)


def badge(kategori):
    st_cfg = utils.STATUS_STYLE.get(
        kategori,
        {"color": "#475569", "bg": "#F1F5F9", "border": "#CBD5E1", "accent": "#64748B"},
    )
    dot = f'<span style="width:7px;height:7px;border-radius:999px;background:{st_cfg["accent"]};display:inline-block;"></span>'
    return (
        f'<span class="badge-pill" style="background:{st_cfg["bg"]};color:{st_cfg["color"]};'
        f'border-color:{st_cfg["border"]};">{dot}{html.escape(str(kategori))}</span>'
    )


def render_page_header(title, description, chip=None):
    chip_html = f'<span class="header-chip">{html.escape(chip)}</span>' if chip else ""
    st.markdown(
        f'<div class="page-header">'
        f'<div><h1 class="page-title">{html.escape(title)}</h1>'
        f'<p class="page-desc">{html.escape(description)}</p></div>'
        f'{chip_html}</div>',
        unsafe_allow_html=True,
    )


def render_kpi_cards(items):
    """items = list of (label, value, foot, icon_key, optional_icon_bg, optional_icon_color)."""
    cards_html = ['<div class="kpi-grid">']
    for item in items:
        label, value, foot, icon_key = item[:4]
        bg = item[4] if len(item) > 4 else "#EFF6FF"
        fg = item[5] if len(item) > 5 else "#2563EB"
        svg = ICONS.get(icon_key, ICONS["layers"])
        cards_html.append(
            f'<div class="kpi-card">'
            f'<div class="kpi-top"><span class="kpi-label">{html.escape(str(label))}</span>'
            f'<span class="kpi-icon" style="background:{bg};color:{fg};">{svg}</span></div>'
            f'<div class="kpi-value">{html.escape(str(value))}</div>'
            f'<div class="kpi-foot">{html.escape(str(foot))}</div>'
            f'</div>'
        )
    cards_html.append("</div>")
    st.markdown("".join(cards_html), unsafe_allow_html=True)


def tabel_fuzzifikasi(der):
    baris = []
    for var, himp in der.items():
        for lbl, mu in himp.items():
            baris.append({
                "Variabel": var,
                "Himpunan": lbl,
                "Derajat Keanggotaan (μ)": round(mu, 4),
                "Status": "Aktif" if mu > 0 else "Tidak Aktif",
            })
    return pd.DataFrame(baris)


def tabel_aturan_aktif(h):
    return pd.DataFrame([
        {
            "Aturan": r["id"],
            "Nilai": r["Nilai"],
            "Penghasilan": r["Penghasilan"],
            "Tanggungan": r["Tanggungan"],
            "α = min(μ)": round(r["alpha"], 4),
            "THEN Skor": r["hasil"],
        }
        for r in h["aktif"]
    ])


def tampil_proses(h):
    """Tampilkan seluruh tahap fuzzy untuk satu hasil inferensi."""
    st.markdown("**1. Fuzzifikasi**")
    st.caption("Mengonversi nilai input numerik menjadi derajat keanggotaan pada setiap himpunan linguistik.")
    st.dataframe(
        tabel_fuzzifikasi(h["derajat"]),
        hide_index=True,
        **_STRETCH,
        column_config={
            "Derajat Keanggotaan (μ)": st.column_config.NumberColumn(format="%.4f"),
        },
    )

    st.markdown(f"**2. Inferensi Mamdani ({len(h['aktif'])} dari {len(fm.ATURAN)} aturan aktif)**")
    st.caption(
        "Firing strength α = MIN(μ Nilai, μ Penghasilan, μ Tanggungan). "
        "Implikasi MIN memotong kurva output setinggi α, lalu agregasi MAX menggabungkan seluruh potongan."
    )
    st.dataframe(
        tabel_aturan_aktif(h),
        hide_index=True,
        **_STRETCH,
        column_config={
            "α = min(μ)": st.column_config.NumberColumn(format="%.4f"),
        },
    )
    tampil_fig(utils.fig_inferensi(h))

    st.markdown("**3. Defuzzifikasi (Centroid)**")
    if h["skor"] is None:
        st.error("Agregasi kosong: tidak ada aturan aktif sehingga centroid tidak dapat dihitung.")
    else:
        st.markdown(
            f'<div class="surface-card" style="padding:0.85rem 1.05rem;margin-top:0.35rem;">'
            f'<div style="font-size:0.82rem;color:#64748B;">Metode Centroid Diskrit (1.001 titik semesta 0–100)</div>'
            f'<div style="font-size:0.98rem;font-weight:600;color:#14213D;margin-top:0.2rem;">'
            f'Skor Crisp = Σ(z · μ(z)) / Σμ(z) = <span style="color:#2563EB;">{h["skor"]:.4f}</span>'
            f'</div></div>',
            unsafe_allow_html=True,
        )


def pindah_halaman(nama):
    st.session_state["halaman_aktif"] = nama


# ------------------------------------------------------------------ 1. DASHBOARD
def halaman_dashboard():
    render_page_header(
        "Dashboard Sistem Pendukung Keputusan",
        "Monitoring dan analisis kelayakan penerima beasiswa menggunakan metode Fuzzy Mamdani.",
        chip="Fuzzy Mamdani · Centroid",
    )

    tabel, _ = _pengujian()
    lulus = int((tabel["Status"] == "Pass").sum())
    total_uji = len(tabel)
    pct_lulus = (lulus / total_uji * 100) if total_uji else 0.0

    render_kpi_cards([
        ("Variabel Input", len(fm.VARIABEL), "Nilai, Penghasilan, Tanggungan", "sliders"),
        ("Aturan Fuzzy", len(fm.ATURAN), "Kombinasi basis aturan IF-THEN", "layers"),
        ("Kasus Pengujian", total_uji, "Skenario uji pada dataset.csv", "clipboard"),
        (
            "Kasus Lulus Uji",
            f"{lulus} / {total_uji}",
            f"Tingkat kesesuaian {pct_lulus:.0f}%",
            "shield",
            "#ECFDF5",
            "#16A34A",
        ),
    ])

    # Cara Kerja Sistem (6 tahapan)
    st.markdown(
        """
        <div class="pipeline-wrap">
            <div class="card-title">Cara Kerja Sistem (Alur Inferensi Fuzzy Mamdani)</div>
            <div class="card-subtitle">Enam tahapan terstruktur dari penerimaan data kriteria hingga penentuan rekomendasi kelayakan.</div>
            <div class="pipeline-grid">
                <div class="step-box">
                    <span class="step-num">01</span>
                    <div class="step-name">Input Data</div>
                    <div class="step-desc">Validasi nilai akademik, penghasilan orang tua, dan tanggungan.</div>
                </div>
                <div class="step-box">
                    <span class="step-num">02</span>
                    <div class="step-name">Fuzzifikasi</div>
                    <div class="step-desc">Konversi angka crisp ke derajat keanggotaan (μ).</div>
                </div>
                <div class="step-box">
                    <span class="step-num">03</span>
                    <div class="step-name">Inferensi</div>
                    <div class="step-desc">Evaluasi 27 aturan IF-THEN dengan operator AND = MIN.</div>
                </div>
                <div class="step-box">
                    <span class="step-num">04</span>
                    <div class="step-name">Agregasi</div>
                    <div class="step-desc">Penggabungan seluruh kurva potongan output memakai MAX.</div>
                </div>
                <div class="step-box">
                    <span class="step-num">05</span>
                    <div class="step-name">Defuzzifikasi</div>
                    <div class="step-desc">Perhitungan titik berat Centroid pada skala 0–100.</div>
                </div>
                <div class="step-box">
                    <span class="step-num">06</span>
                    <div class="step-name">Keputusan</div>
                    <div class="step-desc">Pemetaan ke kategori Layak, Dipertimbangkan, atau Tidak Layak.</div>
                </div>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    col_grafik, col_contoh = st.columns([1.3, 1.0], gap="large")

    with col_grafik:
        st.markdown('<div class="section-heading" style="margin-top:0;">Distribusi Konsekuen Basis Aturan</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Sebaran 27 aturan IF-THEN ke dalam tiga kategori keputusan output.</div>', unsafe_allow_html=True)
        with st.container(border=True):
            tampil_fig(utils.fig_distribusi_aturan())

    with col_contoh:
        st.markdown('<div class="section-heading" style="margin-top:0;">Contoh Perhitungan Referensi</div>', unsafe_allow_html=True)
        st.markdown('<div class="section-sub">Simulasi standar kasus dosen sebagai tolok ukur verifikasi model.</div>', unsafe_allow_html=True)
        h = fm.inferensi(82, 3.5, 4)
        aktif_ids = ", ".join(r["id"] for r in h["aktif"])
        st.markdown(
            f'<div class="surface-card">'
            f'<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:0.85rem;">'
            f'<span style="font-size:0.8rem;font-weight:600;color:#64748B;">KASUS REFERENSI (U11)</span>'
            f'{badge(h["rekomendasi"])}'
            f'</div>'
            f'<div style="display:grid;grid-template-columns:repeat(3,1fr);gap:0.5rem;padding:0.75rem;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:8px;margin-bottom:0.9rem;">'
            f'<div><div style="font-size:0.72rem;color:#64748B;">Nilai</div><div style="font-weight:600;color:#14213D;">82</div></div>'
            f'<div><div style="font-size:0.72rem;color:#64748B;">Penghasilan</div><div style="font-weight:600;color:#14213D;">Rp3,5 jt</div></div>'
            f'<div><div style="font-size:0.72rem;color:#64748B;">Tanggungan</div><div style="font-weight:600;color:#14213D;">4 orang</div></div>'
            f'</div>'
            f'<div style="display:flex;align-items:baseline;justify-content:space-between;margin-bottom:0.45rem;">'
            f'<span style="font-size:0.84rem;color:#64748B;">Skor Defuzzifikasi</span>'
            f'<span style="font-size:1.7rem;font-weight:700;color:#14213D;font-variant-numeric:tabular-nums;">{h["skor"]:.2f} <span style="font-size:0.85rem;font-weight:500;color:#64748B;">/ 100</span></span>'
            f'</div>'
            f'<div style="font-size:0.79rem;color:#64748B;line-height:1.5;">'
            f'Aturan aktif: <strong style="color:#1E293B;">{aktif_ids}</strong> · '
            f'Ambang batas: &lt; {fm.AMBANG_BAWAH:g} Tidak Layak, {fm.AMBANG_BAWAH:g}–&lt;{fm.AMBANG_ATAS:g} Dipertimbangkan, ≥ {fm.AMBANG_ATAS:g} Layak.'
            f'</div></div>',
            unsafe_allow_html=True,
        )
        if st.button("Buka Halaman Penilaian", type="primary", icon=":material/arrow_forward:", **_STRETCH):
            pindah_halaman("Penilaian")
            st.rerun()


# ------------------------------------------------------------------ 2. PENILAIAN
def halaman_penilaian():
    render_page_header(
        "Penilaian Kelayakan Calon Penerima",
        "Masukkan data calon penerima beasiswa untuk menghitung skor kelayakan dan menelusuri proses inferensi fuzzy.",
        chip="Evaluasi Interaktif",
    )

    with st.form("form_penilaian", border=True):
        st.markdown("**Data Calon Penerima & Kriteria Penilaian**")
        nama = st.text_input(
            "Nama Calon Penerima (Opsional)",
            placeholder="Contoh: Ahmad Fauzi",
            help="Identitas calon untuk laporan ringkasan. Jika dikosongkan akan tercatat sebagai 'Tanpa nama'.",
        )
        c1, c2, c3 = st.columns(3, gap="medium")
        with c1:
            nilai = st.number_input(
                "Nilai Akademik (poin)",
                min_value=-1000.0,
                max_value=1000.0,
                value=82.0,
                step=0.5,
                help="Rentang valid: 0 sampai 100 poin. Input di luar rentang akan ditolak oleh validasi.",
            )
            st.caption("Rentang valid: **0 – 100 poin**")
        with c2:
            peng = st.number_input(
                "Penghasilan Orang Tua (juta Rp/bulan)",
                min_value=-1000.0,
                max_value=1000.0,
                value=3.5,
                step=0.1,
                help="Satuan dalam juta rupiah per bulan. Contoh: Rp3.500.000 diisi 3.5.",
            )
            st.caption("Rentang valid: **0 – 15 juta Rp/bulan** (mis. 3.5 = Rp3,5 jt)")
        with c3:
            tang = st.number_input(
                "Jumlah Tanggungan Keluarga (orang)",
                min_value=-1000.0,
                max_value=1000.0,
                value=4.0,
                step=1.0,
                help="Jumlah anggota keluarga yang menjadi tanggungan orang tua. Harus bilangan bulat 0–10.",
            )
            st.caption("Rentang valid: **0 – 10 orang** (bilangan bulat)")

        st.markdown("")
        kirim = st.form_submit_button("Hitung Kelayakan", type="primary", **_STRETCH)

    if not kirim and "hasil_terakhir" not in st.session_state:
        st.info("Lengkapi tiga parameter di atas lalu tekan **Hitung Kelayakan** untuk melihat hasil analisis.")
        return

    if kirim:
        try:
            h = fm.inferensi(nilai, peng, tang)
        except ValueError as e:
            st.error(f"Validasi input gagal: {e}")
            st.session_state.pop("hasil_terakhir", None)
            return
        st.session_state["hasil_terakhir"] = {"h": h, "nama": nama.strip() or "Tanpa nama"}

    paket = st.session_state["hasil_terakhir"]
    h, nama_calon = paket["h"], paket["nama"]
    n, p, t = h["input"]

    st.markdown('<div class="section-heading">HASIL ANALISIS KELAYAKAN</div>', unsafe_allow_html=True)

    # Ringkasan input
    st.markdown(
        f'<div class="input-strip">'
        f'<div class="input-pill"><div class="input-pill-label">Nama Calon</div><div class="input-pill-val">{html.escape(nama_calon)}</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Nilai Akademik</div><div class="input-pill-val">{float(n):g} poin</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Penghasilan Orang Tua</div><div class="input-pill-val">Rp{float(p):g} juta/bln</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Jumlah Tanggungan</div><div class="input-pill-val">{int(float(t))} orang</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )

    if h["skor"] is None:
        st.error("Tidak dapat direkomendasikan: agregasi kosong.")
    else:
        skor_val = float(h["skor"])
        pct = min(max(skor_val, 0.0), 100.0)
        st_cfg = utils.STATUS_STYLE.get(h["rekomendasi"], utils.STATUS_STYLE["TIDAK DAPAT DIREKOMENDASIKAN"])

        st.markdown(
            f'<div class="result-hero" style="border-top: 4px solid {st_cfg["accent"]};">'
            f'<div class="result-top">'
            f'<div>'
            f'<div class="result-overline">Keputusan Rekomendasi</div>'
            f'<div class="result-name">{html.escape(nama_calon)}</div>'
            f'<div style="margin-top:0.55rem;">{badge(h["rekomendasi"])}</div>'
            f'</div>'
            f'<div style="text-align:right;">'
            f'<div style="font-size:0.78rem;font-weight:600;color:#64748B;margin-bottom:0.2rem;">Skor Akhir Kelayakan</div>'
            f'<div class="result-score-wrap">'
            f'<span class="result-score">{skor_val:.2f}</span>'
            f'<span class="result-score-max">/ 100</span>'
            f'</div></div></div>'
            f'<div class="progress-track">'
            f'<div class="progress-fill" style="width:{pct:.2f}%;background:{st_cfg["accent"]};"></div>'
            f'<div class="progress-marker" style="left:{fm.AMBANG_BAWAH}%;" title="Batas Dipertimbangkan ({fm.AMBANG_BAWAH})"></div>'
            f'<div class="progress-marker" style="left:{fm.AMBANG_ATAS}%;" title="Batas Layak ({fm.AMBANG_ATAS})"></div>'
            f'</div>'
            f'<div class="progress-legend">'
            f'<span>0 (Tidak Layak &lt; 37,5)</span>'
            f'<span>37,5 – 64,9 (Dipertimbangkan)</span>'
            f'<span>≥ 65,0 (Layak) · 100</span>'
            f'</div>'
            f'</div>',
            unsafe_allow_html=True,
        )

        with st.container(border=True):
            st.markdown("**Penjelasan Hasil Rekomendasi**")
            for kalimat in utils.penjelasan_hasil(h):
                st.markdown(f"- {kalimat}")

    with st.expander("Detail Perhitungan Fuzzy (Fuzzifikasi, Inferensi & Defuzzifikasi)", expanded=True):
        tampil_proses(h)

    with st.expander("Posisi Input pada Kurva Fungsi Keanggotaan", expanded=False):
        tampil_fig(utils.fig_fungsi_keanggotaan({"Nilai": n, "Penghasilan": p, "Tanggungan": t}))

    ringkas = pd.DataFrame([
        {
            "Calon": nama_calon,
            "Nilai": n,
            "Penghasilan (juta)": p,
            "Tanggungan": t,
            "Skor": round(h["skor"], 4) if h["skor"] is not None else None,
            "Rekomendasi": h["rekomendasi"],
        }
    ])
    st.download_button(
        "Unduh Ringkasan Penilaian (CSV)",
        ringkas.to_csv(index=False).encode("utf-8"),
        file_name="hasil_penilaian.csv",
        mime="text/csv",
        icon=":material/download:",
    )


# ------------------------------------------------------------------ 3. MODEL FUZZY
def halaman_model():
    render_page_header(
        "Spesifikasi Model Fuzzy Mamdani",
        "Dokumentasi matematis variabel input/output, kurva fungsi keanggotaan, basis 27 aturan IF-THEN, dan validasi konsistensi.",
        chip="27 Aturan · 3×3×3",
    )

    # 1. Informasi variabel input dan output
    st.markdown('<div class="section-heading" style="margin-top:0;">1. Informasi Variabel Input dan Output</div>', unsafe_allow_html=True)
    var_rows = []
    for nama, v in fm.VARIABEL.items():
        var_rows.append({
            "Variabel": nama,
            "Peran": "Input",
            "Domain": f"{v['domain'][0]} – {v['domain'][1]}",
            "Satuan": v["satuan"],
            "Himpunan Linguistik": ", ".join(v["himpunan"].keys()),
        })
    var_rows.append({
        "Variabel": "Skor Kelayakan",
        "Peran": "Output",
        "Domain": f"{fm.OUTPUT['domain'][0]} – {fm.OUTPUT['domain'][1]}",
        "Satuan": "poin (0–100)",
        "Himpunan Linguistik": ", ".join(fm.OUTPUT["himpunan"].keys()),
    })
    st.dataframe(pd.DataFrame(var_rows), hide_index=True, **_STRETCH)

    # 2. Grafik fungsi keanggotaan
    st.markdown('<div class="section-heading">2. Grafik Fungsi Keanggotaan</div>', unsafe_allow_html=True)
    with st.container(border=True):
        tampil_fig(utils.fig_fungsi_keanggotaan())

    # 3. Tabel parameter fungsi keanggotaan
    st.markdown('<div class="section-heading">3. Tabel Parameter Fungsi Keanggotaan</div>', unsafe_allow_html=True)
    baris = []
    for var, v in list(fm.VARIABEL.items()) + [("Skor (output)", fm.OUTPUT)]:
        domain_str = f"[{v['domain'][0]}, {v['domain'][1]}]"
        for lbl, (jenis, par) in v["himpunan"].items():
            baris.append({
                "Variabel": var,
                "Domain": domain_str,
                "Himpunan": lbl,
                "Bentuk Kurva": "Trapesium (trapmf)" if jenis == "trap" else "Segitiga (trimf)",
                "Parameter": ", ".join(str(x) for x in par),
            })
    st.dataframe(pd.DataFrame(baris), hide_index=True, **_STRETCH)

    # 4. Basis aturan IF-THEN
    st.markdown('<div class="section-heading">4. Basis Aturan IF-THEN (27 Aturan)</div>', unsafe_allow_html=True)
    filt = st.multiselect(
        "Filter Konsekuen Output",
        ["Tidak Layak", "Dipertimbangkan", "Layak"],
        default=["Tidak Layak", "Dipertimbangkan", "Layak"],
    )
    df = pd.DataFrame([
        {
            "Aturan": r["id"],
            "IF Nilai": r["Nilai"],
            "AND Penghasilan": r["Penghasilan"],
            "AND Tanggungan": r["Tanggungan"],
            "Poin": r["poin"],
            "THEN Skor": r["hasil"],
        }
        for r in fm.ATURAN
        if r["hasil"] in filt
    ])
    if df.empty:
        st.info("Pilih minimal satu kategori konsekuen untuk menampilkan basis aturan.")
    else:
        st.dataframe(df, hide_index=True, **_STRETCH)
    st.caption(
        "Rumus poin aturan: Poin = 2 × tingkat Nilai + tingkat Penghasilan (Rendah bernilai tinggi) + tingkat Tanggungan. "
        "Poin 0–3 → Tidak Layak, Poin 4–5 → Dipertimbangkan, Poin 6–8 → Layak."
    )

    # 5. Validasi aturan
    st.markdown('<div class="section-heading">5. Validasi Konsistensi Basis Aturan</div>', unsafe_allow_html=True)
    p = fm.periksa_aturan()
    render_kpi_cards([
        ("Total Aturan", p["jumlah"], "Seluruh kombinasi rule base", "layers"),
        ("Kombinasi Unik", f"{p['kombinasi_unik']} / 27", "Kelengkapan penuh 100%" if p["lengkap"] else "Belum lengkap", "clipboard", "#ECFDF5", "#16A34A"),
        ("Konflik Aturan", len(p["konflik"]), "IF identik dengan THEN berbeda", "shield", "#ECFDF5" if not p["konflik"] else "#FEF2F2", "#16A34A" if not p["konflik"] else "#B91C1C"),
        ("Pelanggaran Monoton", p["pelanggaran_monoton"], "Konsistensi logika antar-aturan", "shield", "#ECFDF5" if p["pelanggaran_monoton"] == 0 else "#FEF2F2", "#16A34A" if p["pelanggaran_monoton"] == 0 else "#B91C1C"),
    ])


# ------------------------------------------------------------------ 4. HASIL PENGUJIAN
def halaman_pengujian():
    render_page_header(
        "Laporan Pengujian Model Fuzzy",
        "Evaluasi otomatis terhadap 12 skenario uji dari data/dataset.csv yang dijalankan langsung pada mesin inferensi.",
        chip="QA Verification Report",
    )

    tabel, detail = _pengujian()
    total = len(tabel)
    lulus = int((tabel["Status"] == "Pass").sum())
    gagal = total - lulus
    persen = (lulus / total * 100) if total else 0.0

    render_kpi_cards([
        ("Total Kasus Uji", total, "Skenario terdefinisi di dataset.csv", "clipboard"),
        ("Kasus Berhasil (Pass)", lulus, "Output sesuai ekspektasi kategori", "shield", "#ECFDF5", "#16A34A"),
        ("Kasus Gagal (Fail)", gagal, "Deviasi terhadap ekspektasi", "alert", "#ECFDF5" if gagal == 0 else "#FEF2F2", "#16A34A" if gagal == 0 else "#B91C1C"),
        ("Persentase Keberhasilan", f"{persen:.1f}%", "Akurasi kesesuaian kategori uji", "percent", "#EFF6FF", "#2563EB"),
    ])

    if lulus == total:
        st.markdown(
            f'<div class="status-banner" style="background:#ECFDF5;border:1px solid #A7F3D0;color:#166534;">'
            f'<span>{ICONS["shield"]}</span>'
            f'<div><strong>Pengujian Lulus Sempurna ({lulus}/{total}):</strong> Seluruh skenario uji menghasilkan kategori '
            f'rekomendasi yang 100% sesuai dengan ekspektasi desain model Fuzzy Mamdani.</div></div>',
            unsafe_allow_html=True,
        )
    else:
        st.warning(f"{lulus} dari {total} kasus uji sesuai ekspektasi ({gagal} gagal).")

    st.markdown('<div class="section-heading">Tabel Hasil Pengujian</div>', unsafe_allow_html=True)

    def _style_status(val):
        if val == "Pass":
            return "background-color: #ECFDF5; color: #15803D; font-weight: 600;"
        if val == "Fail":
            return "background-color: #FEF2F2; color: #B91C1C; font-weight: 600;"
        return ""

    def _style_kat(val):
        cfg = utils.STATUS_STYLE.get(val)
        if cfg:
            return f"color: {cfg['color']}; font-weight: 600;"
        return ""

    styled_tabel = tabel.style.map(_style_status, subset=["Status"]).map(_style_kat, subset=["Kategori", "Ekspektasi"])
    st.dataframe(
        styled_tabel,
        hide_index=True,
        **_STRETCH,
        column_config={
            "No": st.column_config.NumberColumn("No", format="%d", width="small"),
            "Skenario": st.column_config.TextColumn("Skenario", width="medium"),
            "Nilai": st.column_config.NumberColumn("Nilai", width="small"),
            "Penghasilan (juta)": st.column_config.NumberColumn("Penghasilan (jt)", format="%.1f", width="small"),
            "Tanggungan": st.column_config.NumberColumn("Tanggungan", width="small"),
            "Aturan aktif": st.column_config.TextColumn("Aturan aktif", width="small"),
            "Skor": st.column_config.NumberColumn("Skor", format="%.2f", width="small"),
            "Kategori": st.column_config.TextColumn("Kategori", width="small"),
            "Ekspektasi": st.column_config.TextColumn("Ekspektasi", width="small"),
            "Status": st.column_config.TextColumn("Status", width="small"),
        },
    )

    st.download_button(
        "Unduh Hasil Pengujian (CSV)",
        tabel.to_csv(index=False).encode("utf-8"),
        file_name="hasil_pengujian.csv",
        mime="text/csv",
        icon=":material/download:",
    )

    st.markdown('<div class="section-heading">Grafik Skor Kasus Pengujian</div>', unsafe_allow_html=True)
    with st.container(border=True):
        tampil_fig(utils.fig_skor_pengujian(tabel))

    st.markdown('<div class="section-heading">Detail Inspeksi per Kasus Uji</div>', unsafe_allow_html=True)
    pilih = st.selectbox(
        "Pilih Kasus Uji untuk Diinspeksi",
        tabel["No"].tolist(),
        format_func=lambda i: f"U{i} — {tabel.loc[tabel['No'] == i, 'Skenario'].iloc[0]}",
    )
    idx_row = tabel.index[tabel["No"] == pilih][0]
    row_info = tabel.loc[idx_row]
    h = detail[idx_row]

    st.markdown(
        f'<div class="input-strip">'
        f'<div class="input-pill"><div class="input-pill-label">Kasus & Status</div>'
        f'<div class="input-pill-val">U{int(row_info["No"])} · {html.escape(str(row_info["Status"]))}</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Input (N / P / T)</div>'
        f'<div class="input-pill-val">{h["input"][0]:g} / Rp{h["input"][1]:g} jt / {int(h["input"][2])} org</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Skor Centroid</div>'
        f'<div class="input-pill-val">{h["skor"]:.2f} / 100</div></div>'
        f'<div class="input-pill"><div class="input-pill-label">Kategori Output</div>'
        f'<div class="input-pill-val" style="margin-top:0.25rem;">{badge(h["rekomendasi"])}</div></div>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.info(f"**Ringkasan Analisis:** {utils.analisis_kasus(h)}")
    with st.expander("Lihat Proses Perhitungan Fuzzy Kasus Terpilih", expanded=True):
        tampil_proses(h)


# ------------------------------------------------------------------ 5. SENSITIVITAS
def halaman_sensitivitas():
    render_page_header(
        "Analisis Sensitivitas Variabel",
        "Mengamati perubahan skor kelayakan saat satu variabel digeser di seluruh domain sementara dua variabel lain dijaga tetap.",
        chip="Simulasi Ceteris Paribus",
    )

    with st.container(border=True):
        st.markdown("**Konfigurasi Variabel Tetap & Variabel Target**")
        c0, c1, c2 = st.columns(3, gap="medium")
        nilai = c0.slider("Nilai Akademik Tetap (poin)", 0.0, 100.0, 82.0, 0.5)
        peng = c1.slider("Penghasilan Tetap (juta Rp/bln)", 0.0, 15.0, 3.5, 0.1)
        tang = c2.slider("Tanggungan Tetap (orang)", 0, 10, 4, 1)

        dasar = {"Nilai": nilai, "Penghasilan": peng, "Tanggungan": tang}
        var = st.radio(
            "Pilih Variabel yang Dianalisis",
            ["Nilai", "Penghasilan", "Tanggungan"],
            horizontal=True,
        )

    lo, hi = fm.VARIABEL[var]["domain"]
    langkah = {"Nilai": 1.0, "Penghasilan": 0.25, "Tanggungan": 1.0}[var]
    rentang = [round(x, 4) for x in list(np.arange(lo, hi + langkah / 2, langkah))]
    baris = fm.sensitivitas(var, rentang, dasar)

    skor_list = [b["Skor"] for b in baris]
    skor_min = min(skor_list)
    skor_max = max(skor_list)
    delta = skor_max - skor_min
    idx_min = skor_list.index(skor_min)
    idx_max = skor_list.index(skor_max)

    st.markdown('<div class="section-heading">Kurva Perubahan Skor Kelayakan</div>', unsafe_allow_html=True)
    with st.container(border=True):
        tampil_fig(utils.fig_sensitivitas(var, baris, dasar))

    render_kpi_cards([
        ("Skor Minimum", f"{skor_min:.2f}", f"Pada {var} = {baris[idx_min][var]:g}", "sliders"),
        ("Skor Maksimum", f"{skor_max:.2f}", f"Pada {var} = {baris[idx_max][var]:g}", "shield"),
        ("Rentang Perubahan", f"{delta:.2f} poin", f"Variasi sepanjang domain {lo:g}–{hi:g}", "percent"),
        ("Titik Dasar Saat Ini", f"{fm.inferensi(nilai, peng, tang)['skor']:.2f}", f"{var} = {dasar[var]:g} {fm.VARIABEL[var]['satuan']}", "clipboard"),
    ])

    st.caption(
        "Catatan perilaku Mamdani: kurva dapat membentuk bagian datar (plateau) karena agregasi MAX hanya dipengaruhi "
        "nilai α tertinggi pada tiap himpunan output."
    )

    with st.expander("Tabel Hasil Analisis Sensitivitas", expanded=False):
        df_sens = pd.DataFrame(baris).round(4)
        st.dataframe(df_sens, hide_index=True, **_STRETCH)
        st.download_button(
            "Unduh Tabel Sensitivitas (CSV)",
            df_sens.to_csv(index=False).encode("utf-8"),
            file_name=f"sensitivitas_{var.lower()}.csv",
            mime="text/csv",
            icon=":material/download:",
        )


# ------------------------------------------------------------------ 6. TENTANG
def halaman_tentang():
    render_page_header(
        "Tentang Sistem",
        "Informasi arsitektur, metodologi Fuzzy Mamdani, variabel evaluasi, dan batasan penggunaan aplikasi.",
        chip="Dokumentasi Sistem",
    )

    st.markdown(
        f'<div class="disclaimer-box">'
        f'<strong>Pemberitahuan Penting:</strong> Hasil skor dan kategori yang dihasilkan oleh aplikasi ini merupakan '
        f'<strong>rekomendasi pendukung keputusan akademik</strong>, bukan keputusan resmi pemberian beasiswa. '
        f'Penetapan penerima tetap memerlukan verifikasi dokumen dan tinjauan komite/manusia.'
        f'</div>',
        unsafe_allow_html=True,
    )

    st.markdown("")
    col_a, col_b = st.columns(2, gap="large")

    with col_a:
        st.markdown(
            """
            <div class="surface-card">
                <div class="card-title">Identitas & Deskripsi Sistem</div>
                <div class="card-subtitle">Ringkasan ruang lingkup proyek dan mesin inferensi.</div>
                <p style="font-size:0.88rem;color:#334155;line-height:1.65;margin-bottom:0.75rem;">
                    <strong>Nama Proyek:</strong> Sistem Pendukung Keputusan Penentuan Kelayakan Beasiswa
                    Menggunakan Logika Fuzzy Metode Mamdani.
                </p>
                <p style="font-size:0.88rem;color:#334155;line-height:1.65;margin-bottom:0.75rem;">
                    <strong>Tujuan:</strong> Memodelkan penilaian kelayakan beasiswa berbasis kriteria linguistik yang
                    bersifat relatif ke dalam skor kuantitatif (0–100) yang transparan dan mudah ditelusuri tahap demi tahap.
                </p>
                <p style="font-size:0.88rem;color:#334155;line-height:1.65;margin:0;">
                    <strong>Konfigurasi Model:</strong> 3 variabel input × 3 himpunan fuzzy, 27 aturan IF-THEN lengkap,
                    operator AND = MIN, implikasi MIN, agregasi MAX, dan defuzzifikasi Centroid diskrit pada 1.001 titik.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="surface-card">
                <div class="card-title">Variabel Input & Ambang Keputusan</div>
                <div class="card-subtitle">Kriteria evaluasi dan batas pemetaan kategori output.</div>
                <ul style="font-size:0.86rem;color:#334155;line-height:1.7;padding-left:1.15rem;margin:0;">
                    <li><strong>Nilai Akademik:</strong> Domain 0–100 poin (Rendah, Sedang, Tinggi) — bobot poin 2×.</li>
                    <li><strong>Penghasilan Orang Tua:</strong> Domain 0–15 juta Rp/bulan (Rendah, Sedang, Tinggi).</li>
                    <li><strong>Jumlah Tanggungan:</strong> Domain 0–10 orang bilangan bulat (Sedikit, Sedang, Banyak).</li>
                    <li><strong>Ambang Kategori Output:</strong> Skor &lt; 37,5 <em>Tidak Layak</em>; 37,5 s.d. &lt; 65,0 <em>Dipertimbangkan</em>; ≥ 65,0 <em>Layak</em>.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with col_b:
        st.markdown(
            """
            <div class="surface-card">
                <div class="card-title">Tahapan Perhitungan Mamdani</div>
                <div class="card-subtitle">Alur deterministik yang dijalankan pada setiap penilaian calon.</div>
                <ol style="font-size:0.86rem;color:#334155;line-height:1.75;padding-left:1.2rem;margin:0;">
                    <li><strong>Validasi Input:</strong> Memastikan seluruh nilai berada pada domain valid dan tanggungan berupa bilangan bulat.</li>
                    <li><strong>Fuzzifikasi:</strong> Menghitung derajat keanggotaan μ pada kurva trapesium dan segitiga.</li>
                    <li><strong>Evaluasi Aturan:</strong> Menghitung firing strength α = min(μ₁, μ₂, μ₃) untuk 27 aturan.</li>
                    <li><strong>Implikasi &amp; Agregasi:</strong> Memotong kurva himpunan output setinggi α (MIN) lalu menggabungkannya (MAX).</li>
                    <li><strong>Defuzzifikasi Centroid:</strong> Menghitung titik pusat luas daerah agregasi untuk menghasilkan skor akhir.</li>
                </ol>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
            <div class="surface-card">
                <div class="card-title">Keterbatasan Sistem</div>
                <div class="card-subtitle">Hal-hal teknis yang perlu diperhatikan saat interpretasi hasil.</div>
                <ul style="font-size:0.86rem;color:#334155;line-height:1.7;padding-left:1.15rem;margin:0;">
                    <li>Parameter himpunan, bobot poin (Nilai 2×), dan ambang 37,5 / 65,0 merupakan asumsi desain dan belum dikalibrasi data historis nyata.</li>
                    <li>Rentang skor aktual berada di sekitar 17,95–84,47 akibat sifat matematis centroid pada himpunan bahu (tidak mencapai tepat 0 atau 100).</li>
                    <li>Terdapat plateau dan variasi skor minor (artefak centroid Mamdani saat α kecil) tanpa membalik urutan kategori keputusan.</li>
                    <li>Hanya mengevaluasi tiga kriteria kuantitatif; kelayakan akhir tetap membutuhkan verifikasi administratif.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )


# ------------------------------------------------------------------ NAVIGASI SIDEBAR
HALAMAN = {
    "Dashboard": (halaman_dashboard, ":material/dashboard:"),
    "Penilaian": (halaman_penilaian, ":material/assignment_turned_in:"),
    "Model Fuzzy": (halaman_model, ":material/account_tree:"),
    "Hasil Pengujian": (halaman_pengujian, ":material/verified:"),
    "Sensitivitas": (halaman_sensitivitas, ":material/show_chart:"),
    "Tentang": (halaman_tentang, ":material/info:"),
}

if "halaman_aktif" not in st.session_state or st.session_state["halaman_aktif"] not in HALAMAN:
    st.session_state["halaman_aktif"] = "Dashboard"

with st.sidebar:
    st.markdown(
        f'<div class="sidebar-brand">'
        f'{ICONS["brand"]}'
        f'<div>'
        f'<div class="sidebar-brand-title">SPK BEASISWA FUZZY</div>'
        f'<div class="sidebar-brand-sub">Sistem Pendukung Keputusan</div>'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    st.markdown('<div class="sidebar-section-label">Menu Navigasi</div>', unsafe_allow_html=True)

    aktif = st.session_state["halaman_aktif"]
    for nama, (_, ikon) in HALAMAN.items():
        is_active = nama == aktif
        if st.button(
            nama,
            key=f"nav_{nama}",
            icon=ikon,
            type="primary" if is_active else "secondary",
            **_STRETCH,
        ):
            st.session_state["halaman_aktif"] = nama
            st.rerun()

    st.markdown(
        """
        <div class="sidebar-footer">
            <div class="sidebar-footer-title">Metode Fuzzy Mamdani</div>
            <div class="sidebar-footer-text">
                3 Kriteria Input · 27 Aturan IF-THEN · Centroid 0–100.<br><br>
                <em>Catatan: Hasil sistem berupa rekomendasi, bukan keputusan resmi.</em>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

HALAMAN[st.session_state["halaman_aktif"]][0]()
