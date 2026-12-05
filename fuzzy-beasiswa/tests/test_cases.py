"""
tests/test_cases.py
Unit test mesin fuzzy + pengujian dataset. Jalankan dari folder fuzzy-beasiswa:
    python tests/test_cases.py          (atau: python -m unittest discover -s tests)
Hasil pengujian dataset disimpan ke data/hasil_pengujian.csv
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import fuzzy_model as fm  # noqa: E402
import utils  # noqa: E402


class TestMesinFuzzy(unittest.TestCase):
    def test_contoh_dosen_cocok_laporan_modul2(self):
        h = fm.inferensi(82, 3.5, 4)
        self.assertAlmostEqual(h["skor"], 72.8593, places=3)      # nilai program Modul 2
        self.assertEqual(h["rekomendasi"], "Layak")
        self.assertEqual([r["id"] for r in h["aktif"]], ["R11", "R14", "R20", "R23"])

    def test_fuzzifikasi_contoh_dosen(self):
        d = fm.fuzzifikasi(82, 3.5, 4)
        self.assertAlmostEqual(d["Nilai"]["Sedang"], 0.2, places=4)
        self.assertAlmostEqual(d["Nilai"]["Tinggi"], 0.4667, places=4)
        self.assertAlmostEqual(d["Penghasilan"]["Rendah"], 0.5, places=4)
        self.assertAlmostEqual(d["Penghasilan"]["Sedang"], 0.1667, places=4)
        self.assertEqual(d["Tanggungan"]["Sedang"], 1.0)

    def test_basis_aturan(self):
        p = fm.periksa_aturan()
        self.assertEqual(p["jumlah"], 27)
        self.assertTrue(p["lengkap"])
        self.assertEqual(p["konflik"], [])
        self.assertEqual(p["pelanggaran_monoton"], 0)
        hasil = [r["hasil"] for r in fm.ATURAN]
        self.assertEqual((hasil.count("Tidak Layak"), hasil.count("Dipertimbangkan"), hasil.count("Layak")), (11, 9, 7))

    def test_ambang_keputusan(self):
        self.assertEqual(fm.rekomendasi(37.49), "Tidak Layak")
        self.assertEqual(fm.rekomendasi(37.5), "Dipertimbangkan")
        self.assertEqual(fm.rekomendasi(64.99), "Dipertimbangkan")
        self.assertEqual(fm.rekomendasi(65.0), "Layak")
        self.assertEqual(fm.rekomendasi(None), "TIDAK DAPAT DIREKOMENDASIKAN")

    def test_validasi_input_ditolak(self):
        for args in [(120, 3, 2), (-1, 3, 2), (80, -1, 2), (80, 16, 2), (80, 3, 11),
                     (80, 3, 2.5), ("abc", 3, 2), (None, 3, 2), (float("nan"), 3, 2), (80, float("inf"), 2)]:
            with self.assertRaises(ValueError, msg=str(args)):
                fm.inferensi(*args)

    def test_batas_domain_diterima(self):
        for args in [(0, 0, 0), (100, 15, 10)]:
            self.assertIsNotNone(fm.inferensi(*args)["skor"])

    def test_agregasi_kosong_ditangani(self):
        h = fm.inferensi(95, 13, 0, aturan=fm.ATURAN[:1])   # hanya R1, tidak aktif
        self.assertIsNone(h["skor"])
        self.assertEqual(h["status"], "AGREGASI KOSONG")

    def test_skor_selalu_dalam_rentang_dan_tidak_kosong(self):
        for n in range(0, 101, 10):
            for p in (0, 1.5, 4, 7.5, 11, 15):
                for t in range(0, 11, 2):
                    s = fm.inferensi(n, p, t)["skor"]
                    self.assertIsNotNone(s)
                    self.assertTrue(0 <= s <= 100)

    def test_monoton_level_kategori(self):
        """Memperbaiki satu kriteria tidak boleh menurunkan KATEGORI keputusan."""
        urut = {"Tidak Layak": 0, "Dipertimbangkan": 1, "Layak": 2}
        for p in (1, 6, 12):
            for t in (0, 5, 9):
                ks = [urut[fm.inferensi(n, p, t)["rekomendasi"]] for n in range(0, 101, 5)]
                self.assertEqual(ks, sorted(ks))
        for n in (40, 70, 95):
            for t in (0, 5, 9):
                ks = [urut[fm.inferensi(n, p, t)["rekomendasi"]] for p in [x * 0.5 for x in range(0, 31)]]
                self.assertEqual(ks, sorted(ks, reverse=True))
        for n in (40, 70, 95):
            for p in (1, 6, 12):
                ks = [urut[fm.inferensi(n, p, t)["rekomendasi"]] for t in range(0, 11)]
                self.assertEqual(ks, sorted(ks))


class TestDataset(unittest.TestCase):
    def test_minimal_10_kasus_dan_semua_pass(self):
        tabel, _ = utils.jalankan_pengujian()
        self.assertGreaterEqual(len(tabel), 10)
        gagal = tabel[tabel["Status"] != "Pass"]
        self.assertTrue(gagal.empty, msg=f"Kasus gagal:\n{gagal}")
        tabel.to_csv(ROOT / "data" / "hasil_pengujian.csv", index=False)


if __name__ == "__main__":
    unittest.main(verbosity=2)
