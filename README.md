# Hand Gesture Controller

Aplikasi PySide6 untuk mengumpulkan citra enam gesture, meninjau preprocessing/evaluasi, dan mengendalikan pemutar MP3 internal menggunakan CNN MobileNetV3Small.

**Acuan terbaru:** [Rancangan final dan panduan penelitian](RANCANGAN_FINAL.md) (31 Oktober 2026). Dokumen tersebut menjelaskan struktur dataset per subjek, pemilihan kamera, pembagian partisipan, cara training, evaluasi per kelas/per partisipan, serta protokol uji real-time.

**Notebook TA:** [Preprocessing.ipynb](notebooks/Preprocessing.ipynb), [Pelatihan_Model.ipynb](notebooks/Pelatihan_Model.ipynb), dan [Evaluasi.ipynb](notebooks/Evaluasi.ipynb). Notebook memakai 10 subjek (P01–P10) dengan split 6/2/2: 3.600 citra training, 1.200 validation, dan 1.200 testing dari total 6.000 citra. Notebook pelatihan dan evaluasi menolak berjalan bila manifest tidak sesuai protokol tersebut.

## Menjalankan aplikasi

Gunakan Python 3.11 dalam environment terpisah:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

## Alur penelitian

1. Di **Dataset**, pilih P01–P10, kamera yang terdeteksi, dan kelas gesture. Tekan **Refresh** setelah menyambungkan kamera external. Ambil 100 frame asli untuk setiap pasangan partisipan/kelas: 600 citra per orang, total 6.000 citra. Bounding box hanya tampil sebagai panduan dan tidak masuk ke file.
2. Di **Preprocessing**, pilih kamera di kanan bawah lalu periksa Original Frame, Hand Detection, ROI, dan Final Input. Pengolahan dataset sebenarnya dijalankan oleh script setelah koleksi selesai.
3. Split berdasarkan partisipan: 6 training, 2 validation, 2 testing. Semua citra orang yang sama tetap satu kelompok; manifest dan checksum menyimpan jejak pembagian.
4. Training dilakukan di luar GUI. Model, label, konfigurasi, history, dan manifest disimpan bersama di `models/`.
5. Evaluasi memakai 1.200 citra test. Hasil per kelas, per partisipan, confusion matrix, dan prediksi CSV disimpan di `outputs/evaluation/`.
6. Di **Sistem Kendali**, pilih MP3, buka kamera, lalu aktifkan kendali. Kontrol manual bisa digunakan tanpa model/kamera. Pilih minimal dua lagu untuk menguji Next/Previous.

```powershell
python scripts/preprocess_dataset.py --check-only
python scripts/preprocess_dataset.py
python scripts/train.py --epochs 30 --fine-tune-epochs 15
python scripts/evaluate.py
```

Folder split berisi data dan folder output berisi model tidak ditimpa. Gunakan argumen `--output` baru untuk eksperimen tambahan. `--help` menjelaskan pilihan script. Pengambilan melalui CLI juga tersedia: `python scripts/collect_dataset.py --participant P01 --camera 1`.

## Pengambilan data P11–P15

Untuk P11–P15, gunakan perekam video terpisah: `python scripts/robustness_capture.py`. Pilih kamera, kelas gesture, dan tiga jarak pengambilan. Rekam satu video 15 detik per kelas. Setelah itu jalankan `python scripts/extract_robustness_frames.py --all` untuk mengambil 100 JPG per video dari lima kondisi. Video dan foto disimpan di `datasets/robustness/` tanpa mengubah dataset awal. Petunjuk lengkap ada di [pengambilan data P11–P15](docs/robustness_capture.md).

Citra mentah berupa frame asli dan disimpan dengan struktur `dataset/P01/open_palm/`, `dataset/P01/fist/`, dan seterusnya sampai P10. Nama file berurutan, misalnya `P01_fist_01.jpg`, `P01_fist_02.jpg`, sampai `P01_fist_100.jpg`. `scripts/preprocess_dataset.py` kemudian mendeteksi tangan, membuat ROI 224×224, dan menaruh hasilnya pada split train/validation/test. Auto capture berjalan maksimal sepuluh citra per detik, sehingga 100 citra memerlukan sekitar 10 detik ketika tangan terus terdeteksi.

Input CNN adalah RGB float32 0–255; MobileNetV3 menormalisasi secara internal. Detektor yang dipakai adalah MediaPipe Hands Solutions API pada versi yang dipin, bukan Tasks Hand Landmarker. `hand_gesture.md` dipertahankan sebagai rancangan awal; rincian revisi ada di `RANCANGAN_FINAL.md`.

## Kendali

Gesture yang sama hanya menghasilkan satu aksi selama ditahan. Lepaskan hingga lima frame tidak valid, atau ganti gesture stabil, sebelum aksi berikutnya. Cooldown global tetap berlaku. Threshold awal 0,80, lima frame stabil, dan cooldown 1,5 detik harus ditetapkan menggunakan validation.

Tombol Buka/Tutup kamera, Aktifkan/Nonaktifkan kendali, dan Hentikan semua tetap tersedia di atas panel hasil pengenalan. Hentikan semua juga menghentikan audio. GUI mengendalikan pemutar sendiri, bukan mengirim tombol media sistem.

## Pemeriksaan

```powershell
python -m pip install pytest
python -m pytest tests -q
python scripts/check_ui.py
```

Tes kamera menggunakan simulasi, dan smoke test MediaPipe memakai citra hitam. Tes decoder MP3 opsional menggunakan `outputs/test-audio.mp3` dengan audio dibisukan. Fixture CC0 diunduh dari [contoh audio MDN](https://interactive-examples.mdn.mozilla.net/media/cc0-audio/t-rex-roar.mp3); bukan bagian dataset penelitian.

Screenshot enam halaman dan tampilan penuh Sistem Kendali tersimpan di `outputs/screenshots/`. Model terlatih dan dataset penelitian belum tersedia; tes perangkat lunak bukan bukti accuracy gesture atau keberhasilan kamera nyata.
