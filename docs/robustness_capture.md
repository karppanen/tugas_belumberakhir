# Pengambilan data P11–P15

Jalankan aplikasi terpisah dari folder proyek:

```powershell
python scripts/robustness_capture.py
```

1. Pilih P11–P15, satu dari enam kelas gesture, dan kamera. Tekan **Buka kamera**.
2. Ukur lalu isi jarak dekat, sedang, dan jauh. Angka jarak dicatat sebagai panduan, bukan diukur otomatis oleh kamera.
3. Siapkan pose kelas yang dipilih, lalu tekan **Rekam 15 detik**. Layar menampilkan lima kondisi berturut-turut, masing-masing sekitar tiga detik: jarak sedang dengan tangan tegak, jarak sedang dengan tangan diputar sekitar −35° sampai +35°, jarak sedang dengan tangan agak menyamping, jarak dekat dengan tangan tegak, dan jarak agak jauh dengan tangan tegak. Pertahankan bentuk gesture kelas yang dipilih.
4. Ulangi sampai tiap kelas pada P11–P15 punya satu video. Periksa dulu isi rekamannya. Jika salah, rekam ulang sebelum ekstraksi dan pilih video yang benar secara eksplisit.
5. Jalankan skrip ekstraksi di bawah. Python mengambil 20 frame dari masing-masing kondisi, total 100 JPG per video. Sekitar 0,8 detik awal pergantian kondisi dilewati. Setelah itu periksa foto hasil ekstraksi.

```powershell
python scripts/extract_robustness_frames.py --all
```

Untuk satu kelas saja:

```powershell
python scripts/extract_robustness_frames.py --participant P11 --gesture open_palm
```

Jika ada lebih dari satu video untuk kelas yang sama, pilih file yang benar:

```powershell
python scripts/extract_robustness_frames.py --video "datasets/robustness/videos/P11/open_palm/NAMA_VIDEO.avi"
```

Video asli dan metadata disimpan di `datasets/robustness/videos/P11/open_palm/` dan folder sejenis. Foto JPG utuh disimpan di `datasets/robustness/images/P11/open_palm/`. Kotak deteksi dan ROI tidak digambar pada video maupun JPG. Metadata JSON di samping video menyimpan kelas, partisipan, tiga jarak yang ditetapkan, rentang waktu lima kondisi, dan nomor frame yang dipilih. Foto diambil menurut waktu, sehingga variasi visual tetap perlu diperiksa secara manual.

Folder `dataset/` dan `data/splits/` milik eksperimen awal tidak disentuh. Foto baru perlu diproses dengan aturan ROI yang sama dan dievaluasi menggunakan model yang sudah dilatih. Laporkan hasil klasifikasi terpisah dari hasil uji awal, termasuk foto yang tangannya gagal dideteksi saat preprocessing.
