# SPK Kelayakan Beasiswa - Logika Fuzzy Mamdani (Asesmen Modul 3)

Aplikasi Streamlit yang mengembangkan proyek Asesmen Modul 2 menjadi produk interaktif.
**Prototipe akademik: hasil berupa rekomendasi, bukan keputusan resmi pemberian beasiswa.**

## Problem statement
Penentuan kelayakan beasiswa melibatkan kriteria yang bersifat relatif (nilai "cukup tinggi", penghasilan "cenderung rendah").
Logika fuzzy memodelkan kriteria tersebut secara linguistik dan menghasilkan skor kelayakan 0-100.

## Tujuan sistem
Menghitung skor kelayakan dari nilai akademik, penghasilan orang tua, dan jumlah tanggungan, lalu memberi rekomendasi
(Tidak Layak / Dipertimbangkan / Layak) beserta penjelasan yang dapat dipahami pengguna non-teknis.

## Fitur
- Form input dengan validasi dan pesan kesalahan jelas.
- Fuzzifikasi, inferensi 27 aturan, dan defuzzifikasi ditampilkan tahap demi tahap beserta grafik.
- Keputusan, skor, dan penjelasan hasil dalam bahasa sederhana; unduh ringkasan CSV.
- Halaman model (fungsi keanggotaan, basis aturan), pengujian 12 kasus, dan analisis sensitivitas.

## Model (identik dengan Modul 2, tidak diubah)
| Variabel | Domain | Himpunan (parameter) |
|---|---|---|
| Nilai akademik | 0-100 | Rendah trap(0,0,50,65); Sedang tri(50,70,85); Tinggi trap(75,90,100,100) |
| Penghasilan (juta Rp/bln) | 0-15 | Rendah trap(0,0,2,5); Sedang tri(3,6,9); Tinggi trap(7,11,15,15) |
| Tanggungan (orang) | 0-10 | Sedikit trap(0,0,1,3); Sedang tri(2,4,6); Banyak trap(5,7,10,10) |
| Skor (output) | 0-100 | Tidak Layak trap(0,0,25,45); Dipertimbangkan tri(30,50,70); Layak trap(60,80,100,100) |

**Rule base:** 27 aturan (3x3x3). Poin = 2 x tingkat Nilai + tingkat Penghasilan (rendah = tinggi) + tingkat Tanggungan;
poin 0-3 Tidak Layak, 4-5 Dipertimbangkan, 6-8 Layak (11 / 9 / 7 aturan).
**Inferensi:** Mamdani, AND = MIN, implikasi MIN, agregasi MAX. **Defuzzifikasi:** centroid diskrit (1001 titik, langkah 0,1).
**Kategori:** skor < 37,5 Tidak Layak; 37,5 s.d. < 65 Dipertimbangkan; >= 65 Layak (titik potong himpunan output, Modul 2).

## Struktur folder
```
fuzzy-beasiswa/
  app.py            antarmuka Streamlit
  fuzzy_model.py    mesin fuzzy (tanpa kode UI)
  utils.py          grafik, penjelasan, pemuatan dataset
  requirements.txt
  data/dataset.csv  12 kasus uji (+ hasil_pengujian.csv hasil eksekusi)
  tests/test_cases.py  unit test + pengujian dataset
  assets/           (opsional) letakkan logo.png di sini
```

## Instalasi dan menjalankan (VS Code, Windows, terminal PowerShell)
```
cd fuzzy-beasiswa
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run app.py
```
Jika PowerShell menolak mengaktifkan venv: `Set-ExecutionPolicy -Scope Process Bypass`, lalu ulangi aktivasi.
Menjalankan tes: `python tests/test_cases.py`.

## Dataset
`data/dataset.csv` berisi id, skenario, nilai, penghasilan, tanggungan, dan ekspektasi kategori. Nilai ekspektasi
ditetapkan dari logika aturan sebelum pengujian dijalankan. Kolom skor TIDAK ada di dataset: skor dihitung model saat pengujian.

## Hasil pengujian (hasil eksekusi nyata `python tests/test_cases.py`)
| Kasus | Skenario | Nilai | Penghasilan | Tanggungan | Aturan aktif | Skor | Kategori | Status |
|---|---|---|---|---|---|---|---|---|
| U1 | Semua input rendah | 30 | 1 | 0 | R1 | 17.95 | Tidak Layak | Pass |
| U2 | Semua input sedang | 70 | 6 | 4 | R14 | 50.00 | Dipertimbangkan | Pass |
| U3 | Semua input tinggi | 95 | 12 | 9 | R27 | 84.47 | Layak | Pass |
| U4 | Input minimum | 0 | 0 | 0 | R1 | 17.95 | Tidak Layak | Pass |
| U5 | Input maksimum | 100 | 15 | 10 | R27 | 84.47 | Layak | Pass |
| U6 | Akademik tinggi penghasilan rendah | 95 | 1 | 2 | R19 | 82.41 | Layak | Pass |
| U7 | Akademik tinggi tanggungan tinggi | 92 | 8 | 9 | R24, R27 | 81.64 | Layak | Pass |
| U8 | Akademik rendah penghasilan tinggi | 35 | 13 | 2 | R7 | 20.08 | Tidak Layak | Pass |
| U9 | Kombinasi ekstrem (akademik maks penghasilan maks tanggungan min) | 100 | 15 | 0 | R25 | 50.00 | Dipertimbangkan | Pass |
| U10 | Kombinasi ekstrem (akademik min kebutuhan finansial maks) | 0 | 0 | 10 | R3 | 50.00 | Dipertimbangkan | Pass |
| U11 | Kombinasi normal (contoh dosen) | 82 | 3.5 | 4 | R11, R14, R20, R23 | 72.86 | Layak | Pass |
| U12 | Kombinasi normal (peralihan antarhimpunan) | 60 | 4 | 3 | R2, R5, R11, R14 | 33.34 | Tidak Layak | Pass |

Contoh dosen (82; 3,5; 4) = 72,8593, sama dengan laporan Modul 2.

## Temuan evaluasi (dari grid uji model Modul 2)
- Rentang skor sekitar 17,95-84,47 (tidak pernah 0/100): sifat centroid pada himpunan bahu.
- Tidak ada agregasi kosong; tidak ada pelanggaran monoton pada level kategori.
- Ada penyimpangan skor kecil (maks. sekitar 0,3 s.d. 2,1 poin) dan plateau: artefak centroid Mamdani saat α kecil.
- Nilai Rendah tidak pernah menghasilkan Layak (konsekuensi bobot nilai 2x, asumsi desain).

## Kesimpulan
Sistem memenuhi lima komponen fungsional, memberi hasil yang konsisten dengan laporan Modul 2, menolak input
tidak valid, dan lulus seluruh kasus uji. Parameter dan ambang masih asumsi desain dan belum dikalibrasi data nyata.
