# Audit implementasi — 31 Oktober 2026

Implementasi awal belum berjalan benar dari kamera sampai eksekusi perintah. Perbaikan dilakukan langsung pada kode, termasuk tampilan enam halaman. Spesifikasi aktif: `RANCANGAN_FINAL.md`; `hand_gesture.md` disimpan sebagai rancangan awal.

Revisi Oktober menambahkan pemutar MP3 internal, tata letak Sistem Kendali sesuai referensi, identitas partisipan P01–P10, target 100 citra per kelas per partisipan, split berbasis partisipan, laporan evaluasi per kelas/per partisipan, struktur `dataset/Pxx/kelas`, dan deteksi perangkat kamera pada menu Dataset.

## Temuan dan perbaikan

| Area | Masalah awal | Perbaikan |
| --- | --- | --- |
| Kendali GUI | Memanggil `validator.is_stable()` yang tidak tersedia; command hanya ditampilkan | API validasi diperbaiki; GUI memakai `RealtimeEngine` dan menjalankan controller dengan hasil sukses/gagal |
| Pembacaan kamera | Dua timer membaca satu kamera | Worker tunggal membaca dan memproses frame; GUI mengambil hasil terbaru tanpa antrean frame tak terbatas |
| Respons GUI | Inferensi berjalan di thread GUI | Inferensi dan pemuatan model halaman kendali dipindahkan ke worker |
| Koordinat ROI | `(width, height)` dikembalikan tetapi dibaca sebagai `(height, width)` | Format ukuran diseragamkan; tes frame 640×480 memastikan koordinat tepat |
| Dataset capture | Citra langsung disimpan sebagai ROI 224×224 | Pengambilan menyimpan frame asli tanpa overlay/crop; ROI dan resize 224×224 dilakukan saat script preprocessing membangun split |
| Input model | Inferensi BGR; training RGB; pembagian 255 sebelum normalisasi bawaan MobileNetV3 | Training, evaluasi, dan inferensi memakai RGB float32 0–255 |
| Label kelas | Generator menggunakan urutan alfabet, inferensi menggunakan daftar konfigurasi | Generator mendapat urutan eksplisit; metadata label disimpan dan dibaca dengan validasi dimensi |
| Stabilitas | Frame lama tetap tersimpan saat tangan hilang atau confidence rendah; satu frame bisa terlihat stabil | Buffer direset pada gangguan dan pergantian mode; butuh jumlah frame penuh dengan confidence memadai |
| Cooldown | Validasi langsung mengonsumsi cooldown meskipun command belum berhasil | Validasi tanpa efek samping; cooldown monotonic dicatat setelah eksekusi berhasil |
| Kegagalan | Kamera/model gagal tanpa status jelas; eksekusi gagal tetap terlihat berhasil | Status terlihat; tombol kendali dinonaktifkan tanpa model; kegagalan perintah menghentikan kendali |
| Lifecycle | Kamera dapat tetap aktif di halaman tersembunyi; cleanup halaman tidak dijamin saat jendela ditutup | Perpindahan halaman dan penutupan utama secara eksplisit menghentikan kamera/timer/worker |
| Auto capture | Signal timer dihubungkan ulang setiap start; timer tidak dihentikan saat kamera ditutup | Koneksi timer sekali, stop konsisten, kelas pilihan dipertahankan, berhenti pada target, dan interval 100 ms (maksimal sepuluh citra/detik) |
| Struktur dataset | Folder awal disusun per kelas dan pemilihan kamera belum tersedia | Citra disimpan pada `dataset/P01/open_palm` sampai `dataset/P10/one_finger`; menu Dataset hanya menampilkan kamera yang terdeteksi dan mengunci pilihan selama kamera aktif |
| Fine-tuning | `tf` belum diimpor; parent model tetap dibekukan | Import diperbaiki; parent diaktifkan, hanya layer akhir dilatih, BatchNormalization tetap dibekukan |
| Pemilihan model | Fine-tuning menimpa model transfer learning meskipun hasil memburuk | Bandingkan akurasi validasi dan pulihkan bobot transfer learning bila lebih baik |
| History | File history yang dicari script evaluasi tidak pernah dibuat | History gabungan `training_history.json` disimpan, di samping history setiap tahap |
| Split dataset | Mengulang split dapat menyisakan file lama pada split lain; dataset kosong dianggap selesai | Tolak output berisi file dan preflight jumlah citra setiap kelas sebelum menyalin |
| Evaluasi | Confusion matrix/report gagal saat kelas tidak muncul di testing | Label lengkap dinyatakan eksplisit; input kosong ditolak; metadata kelas diterapkan |
| Tampilan evaluasi | `setText` setelah `setPixmap` menghapus gambar matrix | Gambar tidak lagi dihapus; JSON rusak diberi pesan; metrik tidak tersedia tidak dianggap nol |
| Path dan dependensi | Banyak path bergantung working directory; seaborn tidak ada di requirements; OpenCV ganda | Path utama ditautkan root proyek, seaborn diganti plot scikit-learn, satu distribusi OpenCV |

## Tampilan

Tema navy/teal dengan sidebar, hierarki judul, kartu status, empty state, bar confidence, pemetaan gesture, dan preview yang menjaga rasio citra. Beranda menampilkan jumlah dataset dan keberadaan file model aktual. Halaman dataset juga menampilkan contoh citra kelas terpilih. Halaman dapat digulir pada layar pendek.

Render tersimpan di `outputs/screenshots/`, termasuk `controller-full-1280.png`, `preprocessing-1280.png`, dan `dataset-980.png`. Keenam halaman diuji pada 1280×820 dan 980×640; judul preview preprocessing berada di dalam panel dan tidak ada overflow horizontal pada kondisi yang diuji. Font Windows dimuat eksplisit oleh script render karena platform Qt offscreen tidak menemukan font sistem secara otomatis.

## Bukti pengujian

- Suite regresi logika dan GUI: **46 tes lulus** pada pemeriksaan akhir (74,62 detik), termasuk penyimpanan frame asli, preprocessing ROI 224×224, split 9 subjek, deteksi kamera external, evaluasi per partisipan, media player, dan tampilan GUI.
- Model Keras sintetis benar-benar disimpan/dimuat untuk memverifikasi urutan label.
- MobileNetV3Small dibangun dengan `weights=None` untuk tes offline; satu langkah training membuktikan bobot layer yang dibuka berubah.
- Evaluasi sintetis menghasilkan confusion matrix 6×6 meskipun hanya satu kelas muncul pada test.
- MediaPipe dijalankan pada frame hitam sintetis dan mengembalikan hasil tanpa tangan.
- `compileall` lulus; `pip check` pada environment yang tersedia tidak melaporkan dependensi rusak.
- File MP3 nyata diuji pada backend multimedia Windows; load, play/pause, seek/next, volume, stop, dan cleanup berhasil. Kamera fisik tetap perlu diverifikasi saat pilot.

## Batas verifikasi

Dataset asli, model terlatih, dan laporan evaluasi belum tersedia saat pemeriksaan. Karena itu, akurasi enam gesture, FPS/latensi kamera, dan success rate kendali gesture nyata belum dapat diklaim. Pipeline perangkat lunak dan pemutar MP3 telah diuji; hasil penelitian tetap harus berasal dari pengambilan data, training, evaluasi offline, dan uji real-time aktual.

Detektor masih memakai **MediaPipe Hands Solutions API** pada versi yang dipin (`0.10.14`), bukan **Tasks Hand Landmarker** seperti nama dalam spesifikasi. Keduanya berperan sebagai pendeteksi ROI; CNN tetap menjadi pengklasifikasi. Migrasi ke Tasks membutuhkan aset `.task` dan penyesuaian API tersendiri.

Split utama sekarang dilakukan secara deterministik berdasarkan partisipan: 6 training, 2 validation, dan 2 testing. Dengan 10 partisipan dan 100 citra per kelas, set test berisi 1.200 citra: 200 per kelas dan 600 per partisipan test. Manifest dan checksum menyimpan pembagian agar eksperimen dapat direproduksi.

## Referensi teknis

- [Dokumentasi MobileNetV3 Keras](https://keras.io/2/api/applications/mobilenet/): input 0–255 ketika preprocessing internal aktif.
- [Panduan transfer learning TensorFlow](https://www.tensorflow.org/guide/keras/transfer_learning): aktivasi trainable, compile ulang, serta perlakuan BatchNormalization saat fine-tuning.
- [Group-wise cross-validation scikit-learn](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data): pemisahan berdasarkan subjek untuk mengukur generalisasi ke subjek baru.
- [QMediaPlayer Qt for Python](https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QMediaPlayer.html): API pemutaran media yang dipakai aplikasi.
