"""
fuzzy_model.py
Mesin fuzzy Mamdani untuk SPK Kelayakan Beasiswa (Asesmen Modul 3).

Model DIPINDAHKAN APA ADANYA dari Modul 2 (Sistem_Kelayakan_Beasiswa.py):
fungsi keanggotaan, 27 aturan, implikasi MIN, agregasi MAX, centroid diskrit.
File ini tidak berisi kode antarmuka (Streamlit) agar logika terpisah dari tampilan.
"""
import math
import numpy as np

EPS = 1e-12


# ---------------------------------------------------------------- 1. Fungsi keanggotaan
def trapmf(x, a, b, c, d):
    """Trapesium (a, b, c, d). Bahu tepi semesta (a == b atau c == d) bernilai 1 di titik tepi."""
    x = float(x)
    if (x == a == b) or (x == c == d):
        return 1.0
    if x <= a or x >= d:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    if x <= c:
        return 1.0
    return (d - x) / (d - c)


def trimf(x, a, b, c):
    """Segitiga (a, b, c)."""
    x = float(x)
    if x == b:
        return 1.0
    if x <= a or x >= c:
        return 0.0
    if x < b:
        return (x - a) / (b - a)
    return (c - x) / (c - b)


def derajat(spec, x):
    """spec = ('trap', (a,b,c,d)) atau ('tri', (a,b,c))."""
    jenis, p = spec
    return trapmf(x, *p) if jenis == "trap" else trimf(x, *p)


def kurva(spec, z):
    return np.array([derajat(spec, v) for v in z])


# ---------------------------------------------------------------- 2. Database variabel (Tabel 2 Modul 2)
VARIABEL = {
    "Nilai": {"domain": (0, 100), "satuan": "poin", "himpunan": {
        "Rendah": ("trap", (0, 0, 50, 65)),
        "Sedang": ("tri", (50, 70, 85)),
        "Tinggi": ("trap", (75, 90, 100, 100))}},
    "Penghasilan": {"domain": (0, 15), "satuan": "juta Rp/bulan", "himpunan": {
        "Rendah": ("trap", (0, 0, 2, 5)),
        "Sedang": ("tri", (3, 6, 9)),
        "Tinggi": ("trap", (7, 11, 15, 15))}},
    "Tanggungan": {"domain": (0, 10), "satuan": "orang", "himpunan": {
        "Sedikit": ("trap", (0, 0, 1, 3)),
        "Sedang": ("tri", (2, 4, 6)),
        "Banyak": ("trap", (5, 7, 10, 10))}},
}
OUTPUT = {"nama": "Skor", "domain": (0, 100), "himpunan": {
    "Tidak Layak": ("trap", (0, 0, 25, 45)),
    "Dipertimbangkan": ("tri", (30, 50, 70)),
    "Layak": ("trap", (60, 80, 100, 100))}}

Z = np.linspace(OUTPUT["domain"][0], OUTPUT["domain"][1], 1001)  # semesta output, langkah 0,1
OUTPUT_KURVA = {lbl: kurva(spec, Z) for lbl, spec in OUTPUT["himpunan"].items()}

# Ambang keputusan = titik potong himpunan output bersebelahan (Modul 2, Praktikum 1)
AMBANG_BAWAH, AMBANG_ATAS = 37.5, 65.0


def rekomendasi(skor):
    if skor is None:
        return "TIDAK DAPAT DIREKOMENDASIKAN"
    if skor < AMBANG_BAWAH:
        return "Tidak Layak"
    return "Dipertimbangkan" if skor < AMBANG_ATAS else "Layak"


# ---------------------------------------------------------------- 3. Validasi dan fuzzifikasi
def validasi_input(nilai, penghasilan, tanggungan):
    data = {"Nilai": nilai, "Penghasilan": penghasilan, "Tanggungan": tanggungan}
    bersih = {}
    for nama, v in data.items():
        try:
            v = float(v)
        except (TypeError, ValueError):
            raise ValueError(f"{nama} harus berupa angka, diterima: {v!r}")
        if not math.isfinite(v):
            raise ValueError(f"{nama} tidak valid (NaN/tak hingga).")
        lo, hi = VARIABEL[nama]["domain"]
        if v < lo or v > hi:
            raise ValueError(f"{nama} = {v} di luar domain [{lo}, {hi}] {VARIABEL[nama]['satuan']}")
        bersih[nama] = v
    if not bersih["Tanggungan"].is_integer():
        raise ValueError("Tanggungan harus bilangan bulat (jumlah orang).")
    return bersih


def fuzzifikasi(nilai, penghasilan, tanggungan):
    x = validasi_input(nilai, penghasilan, tanggungan)
    return {nama: {lbl: derajat(spec, x[nama]) for lbl, spec in VARIABEL[nama]["himpunan"].items()}
            for nama in VARIABEL}


# ---------------------------------------------------------------- 4. Basis aturan 27 kombinasi (Tabel 4-5 Modul 2)
T_NILAI = {"Rendah": 0, "Sedang": 1, "Tinggi": 2}
T_PENGHASILAN = {"Tinggi": 0, "Sedang": 1, "Rendah": 2}   # penghasilan rendah = prioritas bantuan tinggi
T_TANGGUNGAN = {"Sedikit": 0, "Sedang": 1, "Banyak": 2}


def poin(n, p, t):
    """Poin = 2 x tingkat nilai + tingkat penghasilan + tingkat tanggungan (rentang 0..8)."""
    return 2 * T_NILAI[n] + T_PENGHASILAN[p] + T_TANGGUNGAN[t]


def konsekuen(pt):
    if pt <= 3:
        return "Tidak Layak"
    return "Dipertimbangkan" if pt <= 5 else "Layak"


def buat_aturan():
    aturan = []
    for n in T_NILAI:
        for p in ("Rendah", "Sedang", "Tinggi"):
            for t in T_TANGGUNGAN:
                pt = poin(n, p, t)
                aturan.append({"id": f"R{len(aturan) + 1}", "Nilai": n, "Penghasilan": p,
                               "Tanggungan": t, "poin": pt, "hasil": konsekuen(pt)})
    return aturan


ATURAN = buat_aturan()


def teks_aturan(r):
    return (f"{r['id']}: IF Nilai {r['Nilai']} AND Penghasilan {r['Penghasilan']} "
            f"AND Tanggungan {r['Tanggungan']} THEN Skor {r['hasil']}")


def periksa_aturan(aturan=None):
    """Kelengkapan (27 kombinasi), konflik (IF sama, THEN beda), dan konsistensi monoton antar aturan."""
    aturan = ATURAN if aturan is None else aturan
    peta, konflik = {}, []
    for r in aturan:
        k = (r["Nilai"], r["Penghasilan"], r["Tanggungan"])
        if k in peta and peta[k] != r["hasil"]:
            konflik.append(r["id"])
        peta[k] = r["hasil"]
    urut = {"Tidak Layak": 0, "Dipertimbangkan": 1, "Layak": 2}
    pelanggaran = 0
    for (n, p, t), h in peta.items():
        for kamus, idx in ((list(T_NILAI), 0), (["Tinggi", "Sedang", "Rendah"], 1), (list(T_TANGGUNGAN), 2)):
            kunci = [n, p, t]
            i = kamus.index(kunci[idx])
            if i + 1 < len(kamus):
                kunci[idx] = kamus[i + 1]
                if urut[peta[tuple(kunci)]] < urut[h]:
                    pelanggaran += 1
    return {"jumlah": len(aturan), "kombinasi_unik": len(peta), "lengkap": len(peta) == 27,
            "konflik": konflik, "pelanggaran_monoton": pelanggaran}


# ---------------------------------------------------------------- 5. Mesin inferensi Mamdani
def evaluasi_aturan(der, aturan):
    """Firing strength: alpha = min(mu_nilai, mu_penghasilan, mu_tanggungan) (AND = MIN)."""
    hasil = []
    for r in aturan:
        a = min(der["Nilai"][r["Nilai"]], der["Penghasilan"][r["Penghasilan"]],
                der["Tanggungan"][r["Tanggungan"]])
        hasil.append({**r, "alpha": a})
    return hasil


def implikasi_agregasi(evaluasi):
    """Implikasi MIN (potong himpunan output setinggi alpha), agregasi MAX seluruh aturan aktif."""
    agregat = np.zeros_like(Z)
    potongan = []
    for r in evaluasi:
        if r["alpha"] > 0:
            p = np.minimum(r["alpha"], OUTPUT_KURVA[r["hasil"]])
            potongan.append((r["id"], r["hasil"], r["alpha"], p))
            agregat = np.maximum(agregat, p)
    return potongan, agregat


def centroid(z, mu):
    """Centroid diskrit: sum(z*mu)/sum(mu). None bila agregasi kosong (tanpa pembagian nol)."""
    penyebut = float(np.sum(mu))
    if penyebut < EPS:
        return None
    return float(np.sum(z * mu) / penyebut)


def inferensi(nilai, penghasilan, tanggungan, aturan=None):
    aturan = ATURAN if aturan is None else aturan
    der = fuzzifikasi(nilai, penghasilan, tanggungan)
    evaluasi = evaluasi_aturan(der, aturan)
    potongan, agregat = implikasi_agregasi(evaluasi)
    skor = centroid(Z, agregat)
    alpha_label = {}
    for r in evaluasi:
        alpha_label[r["hasil"]] = max(alpha_label.get(r["hasil"], 0.0), r["alpha"])
    return {"input": (nilai, penghasilan, tanggungan), "derajat": der, "evaluasi": evaluasi,
            "aktif": [r for r in evaluasi if r["alpha"] > 0], "alpha_label": alpha_label,
            "potongan": potongan, "agregat": agregat, "skor": skor,
            "rekomendasi": rekomendasi(skor),
            "status": "OK" if skor is not None else "AGREGASI KOSONG"}


# ---------------------------------------------------------------- 6. Sensitivity analysis
def sensitivitas(variabel, nilai_list, dasar):
    """Ubah satu variabel, dua lainnya tetap pada `dasar` (dict Nilai/Penghasilan/Tanggungan)."""
    baris = []
    for v in nilai_list:
        x = dict(dasar)
        x[variabel] = v
        r = inferensi(x["Nilai"], x["Penghasilan"], x["Tanggungan"])
        baris.append({variabel: v, "Skor": r["skor"], "Rekomendasi": r["rekomendasi"]})
    return baris
