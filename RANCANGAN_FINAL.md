# Rancangan final aplikasi dan protokol penelitian

Revisi 31 Oktober 2026. Dokumen ini menyelaraskan `hand_gesture.md`, rancangan TXT yang diberikan, screenshot Sistem Kendali, dan implementasi aktual. Rancangan awal tetap disimpan sebagai riwayat.

Protokol final memakai 10 subjek (P01–P10) dengan split 6/2/2: 3.600 citra training, 1.200 validation, dan 1.200 testing. Notebook pelatihan dan evaluasi menolak berjalan bila manifest bukan `participant_holdout_6_2_2` atau jumlah citranya bukan 6.000. Catatan 1 November 2026 sempat memakai 9 subjek dengan split 6/1/2 karena P10 belum selesai; catatan itu kini hanya berlaku sebagai riwayat.

## 1. Ruang lingkup

Aplikasi desktop mengenali enam gesture statis menggunakan CNN MobileNetV3Small, lalu mengendalikan **pemutar MP3 internal**. MediaPipe hanya menentukan landmark dan ROI; MediaPipe tidak menjadi pengklasifikasi gesture.

Implementasi detektor saat ini menggunakan **MediaPipe Hands Solutions API 0.10.14**, bukan Tasks Hand Landmarker. Dalam penulisan, gunakan nama yang sesuai implementasi ini. Migrasi ke Tasks Hand Landmarker merupakan pekerjaan berbeda dan membutuhkan aset model `.task`.

Pelatihan tetap dilakukan melalui script di luar GUI. Ini sesuai ruang lingkup aplikasi inferensi dan tidak mengurangi fungsi penelitian. GUI menyediakan enam menu: Beranda, Dataset, Preprocessing, Evaluasi, Sistem Kendali, dan Tentang.

## 2. Tampilan dan perilaku Sistem Kendali

- Bagian atas: preview kamera di kiri; hasil pengenalan dan status media di kanan.
- Tombol **Buka/Tutup kamera**, **Aktifkan/Nonaktifkan kendali**, dan **Hentikan semua** dipertahankan di bagian atas panel kanan.
- Status media menampilkan judul file, keadaan pemutar, jumlah lagu, dan volume. Pemilihan MP3 mendukung satu atau beberapa lagu.
- Di bawahnya terdapat pemutar musik: timeline, waktu, Sebelumnya, Putar/Jeda, Stop, volume, dan pemilihan MP3.
- Panel pemetaan gesture berada di bawah pemutar. Halaman dapat digulir seperti referensi screenshot.
- Kontrol manual dapat diuji tanpa kamera/model. Kendali gesture memerlukan kamera aktif, model valid, dan MP3 siap.
- Hentikan semua menghentikan kamera, kendali, dan musik. Tutup kamera hanya menghentikan kamera/kendali. Berpindah menu menghentikan aktivitas halaman kendali.
- Berikutnya/Sebelumnya membutuhkan minimal dua lagu; playlist berputar dari akhir ke awal dan sebaliknya. Perintah tersebut mulai memutar lagu tujuan. Pada akhir lagu tanpa perintah baru, pemutar berhenti.

| Gesture | Perintah pemutar internal |
| --- | --- |
| Open Palm | Putar / Jeda |
| Fist | Stop |
| Thumb Up | Volume +10 poin persentase |
| Thumb Down | Volume -10 poin persentase |
| Two Fingers | Lagu berikutnya |
| One Finger | Lagu sebelumnya |

Perintah GUI diteruskan ke `QMediaPlayer` di thread GUI; tidak mengirim tombol media ke aplikasi lain. Worker kamera mengirim permintaan perintah melalui signal dan menunggu pengakuan penerimaan. Frame preview boleh diganti oleh frame terbaru, tetapi permintaan perintah memakai jalur terpisah agar tidak hilang akibat refresh preview.

Pada Windows dengan PySide6 6.7 yang dipin proyek, pemutar memilih backend native Windows. Pengujian lokal menemukan hang pada backend FFmpeg saat seek lalu berpindah lagu; urutan yang sama berhasil pada backend native. Konfigurasi backend eksplisit dari environment tetap dihormati.

## 3. Validasi gesture

Konfigurasi awal: confidence minimal 0,80, lima frame berurutan, cooldown global 1,5 detik. Ini nilai awal yang perlu ditentukan menggunakan data/sesi validasi, bukan dioptimalkan berdasarkan hasil test.

Satu gesture stabil menghasilkan satu aksi. Gesture yang terus ditahan tidak mengulang aksi setelah cooldown habis. Untuk mengulang gesture yang sama, lepaskan tangan sampai minimal lima frame tidak valid/tidak terdeteksi, lalu tampilkan gesture kembali. Gesture lain yang stabil juga dapat menghasilkan aksi setelah cooldown. Satu frame yang berkedip/hilang tidak langsung mengaktifkan ulang gesture lama.

Cooldown dicatat setelah pemutar menerima perintah. Penerimaan perintah bukan bukti bahwa suara benar-benar terdengar; error decoder dan status playback ditampilkan terpisah. Uji fungsional harus mengamati efek aktual pada pemutar.

## 4. Preprocessing yang sama untuk dataset dan inferensi

1. Frame kamera dicerminkan.
2. MediaPipe mendeteksi tangan dan bounding box.
3. Tahap pengambilan Dataset menyimpan frame asli yang sudah di-mirror, tanpa landmark, kotak, crop, atau resize. Bounding box pada preview hanya menjadi panduan posisi tangan.
4. Saat `scripts/preprocess_dataset.py` dijalankan, MediaPipe mendeteksi tangan pada citra asli, margin diterapkan sekali, ROI diambil dari frame bersih, lalu diubah menjadi 224×224 untuk folder split dan input CNN. Augmentasi tidak disimpan sebagai sampel asli tambahan.
5. Input CNN berupa RGB `float32` pada rentang 0–255. Normalisasi berlangsung di layer internal MobileNetV3.
6. Augmentasi hanya untuk training. Validation, test, dan inferensi tidak menggunakan augmentasi acak.

Judul Original Frame, Hand Detection, ROI / Crop, dan Final Input menjadi QLabel di dalam QFrame, sehingga tidak berada di luar batas panel. Final Input memvisualisasikan citra yang dikirim ke CNN; nilai float/normalisasi internal dijelaskan di bawah panel.

### 4.1 Arsitektur model dan normalisasi input

Bagian ini menjadi acuan penulisan metode. Nilai di bawah ini sudah diverifikasi terhadap kode dan implementasi library yang benar-benar dipakai.

| Aspek | Nilai aktual | Sumber |
| --- | --- | --- |
| Framework | TensorFlow 2.16.1 + Keras 3.3.3, API `tensorflow.keras` | `requirements.txt` |
| Arsitektur | `tf.keras.applications.MobileNetV3Small` | `src/training/build_model.py` |
| Bobot awal | `weights="imagenet"` (ImageNet, 1000 kelas) | `src/training/build_model.py` |
| `include_top` | `False` (tanpa kepala klasifikasi ImageNet) | `src/training/build_model.py` |
| `include_preprocessing` | `True` | `src/training/build_model.py` |
| Ukuran input | 224 × 224 × 3, RGB | `config/config.py` |
| Kepala baru | GlobalAveragePooling2D → Dropout(0,3) → Dense(128, relu) → Dropout(0,3) → Dense(6, softmax) | `src/training/build_model.py` |
| Loss | categorical crossentropy | `src/training/train_model.py` |
| Optimizer | Adam 1e-3 (transfer learning), Adam 1e-4 (fine-tuning) | `config/config.py` |
| Fine-tuning | 20 layer teratas dibuka, layer BatchNorm tetap beku | `src/training/build_model.py` |
| Callback | ModelCheckpoint (`val_accuracy`), EarlyStopping (patience 10, restore best), ReduceLROnPlateau (`val_loss`) | `src/training/train_model.py` |
| Ukuran batch | 32 | `config/config.py` |
| Total parameter | 1.013.750 (74.630 dapat dilatih pada tahap transfer learning, 939.120 beku) | hasil perhitungan `model.count_params()` |

**Normalisasi input.** `include_preprocessing=True` menambahkan satu layer `Rescaling(scale=1/127.5, offset=-1.0)` di dalam model. Jadi model menerima citra RGB `float32` pada rentang **0–255**, lalu memetakannya secara internal ke rentang **[-1, 1]**.

Semua jalur masukan memakai rentang yang sama, sehingga tidak ada ketidaksesuaian antara training, evaluasi, dan aplikasi:

| Jalur | Sumber nilai | Rentang | Channel |
| --- | --- | --- | --- |
| Training & validation | `ImageDataGenerator(rescale=None)` | 0–255 | RGB |
| Test / evaluasi | `tf.keras.preprocessing.image.load_img` → `float32` | 0–255 | RGB |
| Inferensi real-time | `cv2.cvtColor(BGR2RGB)` → `float32` | 0–255 | RGB |

Catatan penting untuk penulisan:

1. **Jangan menulis bahwa input dinormalisasi ke 0–1.** Pembagian 255 tidak dilakukan di luar model. Yang terjadi adalah pemetaan internal 0–255 → [-1, 1] oleh layer Rescaling milik MobileNetV3Small.
2. Pada Keras 3, fungsi `preprocess_input()` sudah menjadi *placeholder* yang tidak melakukan apa pun; seluruh logika preprocessing berada di dalam layer model. Karena itu layer tersebut ikut tersimpan di berkas `.keras` dan tidak perlu dipanggil manual saat inferensi.
3. `rescale=None` ditulis eksplisit di `src/dataset/dataset_loader.py` karena nilai default `ImageDataGenerator` berbeda antar versi Keras (Keras 2 memakai 1/255, Keras 3 memakai `None`). Menulisnya eksplisit mencegah bug diam-diam bila dependensi proyek berubah.
4. `horizontal_flip=False` pada augmentasi disengaja. Data sudah direkam dalam kondisi mirror (`cv2.flip(frame, 1)`), sehingga pembalikan horizontal akan membuat citra training tidak konsisten dengan kondisi penggunaan aplikasi.
5. MediaPipe hanya berfungsi sebagai detektor tangan dan pembentuk ROI. **MediaPipe bukan pengklasifikasi gesture** dan tidak ikut belajar. Pengklasifikasi gesture sepenuhnya adalah CNN MobileNetV3Small.

## 5. Pengambilan data: 10 partisipan

Gunakan ID P01 sampai P10 secara konsisten. Tetapkan satu ID untuk satu orang selama seluruh penelitian.

| Satuan | Jumlah |
| --- | ---: |
| Citra per kelas per partisipan | 100 |
| Kelas gesture | 6 |
| Citra per partisipan | 600 |
| Partisipan | 10 |
| Citra per kelas seluruh partisipan | 1.000 |
| Total citra asli | 6.000 |

Di menu Dataset, pilih partisipan dan kelas sebelum mengambil citra. Target berhenti pada 100 citra untuk kombinasi partisipan/kelas tersebut. Pergantian partisipan atau kelas menghentikan auto capture dan membuang ROI sebelumnya agar tidak salah label.

Pilih sumber kamera pada menu Dataset sebelum membuka kamera. Daftar hanya menampilkan perangkat yang terdeteksi Windows/OpenCV; tekan **Refresh** setelah menyambungkan kamera external. Menu Preprocessing memiliki pemilih kamera tersendiri di kanan bawah sebelum preview dimulai.

Nama file mempertahankan identitas, kelas, dan nomor urut, misalnya:

```text
dataset/P01/open_palm/P01_open_palm_01.jpg
```

Folder utama dibagi per partisipan, kemudian per kelas. Script preprocessing mengubahnya menjadi folder kelas pada setiap split agar kompatibel dengan loader. Nama file tetap memuat ID partisipan untuk audit dan evaluasi.

Untuk variasi data, ambil 100 citra dalam beberapa blok, misalnya lima blok × 20, dengan perubahan ringan posisi, jarak, orientasi, atau pencahayaan sesuai kondisi penelitian. Auto capture dibatasi maksimal sepuluh citra per detik; 100 citra memerlukan sekitar 10 detik saat tangan selalu terdeteksi. Jangan memenuhi target hanya dengan 100 frame hampir sama dari pose yang tidak berubah. Catat kamera, resolusi, jarak, tangan yang digunakan, latar, pencahayaan, sesi, dan pedoman pose. Augmentasi tidak dihitung sebagai tambahan partisipan atau citra asli.

## 6. Pembagian data dan unit pengujian

**Rekomendasi protokol utama:** generalisasi ke partisipan yang tidak terlihat saat training. Karena banyak citra berasal dari orang yang sama, unit pemisahan adalah partisipan. Hasil pengujian dianalisis per kelas dan per partisipan; keduanya saling melengkapi.

| Split | Partisipan | Citra per kelas | Total citra | Fungsi |
| --- | ---: | ---: | ---: | --- |
| Training | 6 | 600 | 3.600 | Memperbarui bobot CNN |
| Validation | 2 | 200 | 1.200 | Memilih model/epoch dan parameter sistem |
| Testing | 2 | 200 | 1.200 | Mengukur performa akhir setelah pilihan dikunci |
| Total | 10 | 1.000 | 6.000 | |

Script mengacak ID dengan seed 42, kemudian mengunci seluruh citra orang yang sama ke satu split. Pembagian default:

- Training: P03, P04, P06, P07, P08, P09.
- Validation: P05, P10.
- Testing: P01, P02.

Penetapan ID dan seed dilakukan sebelum melihat hasil model; jangan memilih split berdasarkan skor yang paling tinggi. Rasio 6/2/2 adalah pilihan praktis untuk penelitian ini, bukan aturan universal. Dengan 10 orang, rasio 70/15/15 tidak dapat tepat dipenuhi dengan partisipan utuh.

Pemilihan unit kelompok mengikuti prinsip evaluasi data berkelompok: identitas kelompok harus dipisahkan untuk menilai generalisasi ke kelompok baru. [Panduan scikit-learn](https://scikit-learn.org/stable/modules/cross_validation.html#cross-validation-iterators-for-grouped-data).

**Jika ingin semua 10 orang bergiliran menjadi test independen**, gunakan leave-one-participant-out: 10 putaran, satu orang sebagai test, validasi hanya dari sembilan orang sisanya, dan model diinisialisasi/dilatih ulang pada setiap putaran. Laporkan rata-rata dan variasi antarpartisipan. Ini lebih mahal dan belum diotomatisasi oleh script holdout saat ini; jangan menyebut hasil satu holdout sebagai hasil LOSO.

Jangan membagi citra acak dari semua orang lalu mengklaim pengujian terhadap orang baru. Split per citra dapat menjawab pertanyaan tentang orang yang sudah dikenal, tetapi klaim penelitiannya berbeda.

## 7. Langkah pelatihan dan evaluasi

Dari root proyek, dengan environment Python 3.11 dan dependensi `requirements.txt`:

```powershell
# Setelah koleksi selesai: periksa kelengkapan tanpa menyalin file
python scripts/preprocess_dataset.py --check-only

# Buat split partisipan dan manifest
python scripts/preprocess_dataset.py

# Transfer learning 30 epoch maksimum, lalu fine-tuning 15 epoch maksimum
python scripts/train.py --epochs 30 --fine-tune-epochs 15

# Evaluasi final, setelah keputusan model/parameter dikunci
python scripts/evaluate.py

# Jalankan aplikasi dan buka menu Evaluasi / Sistem Kendali
python app.py
```

Early stopping dapat menghentikan training lebih cepat. Bobot ImageNet mungkin diunduh pada training pertama. Waktu training bergantung perangkat keras; jumlah epoch bukan jaminan akurasi.

Pemeriksaan koleksi menolak ID tidak diketahui, jumlah tidak sesuai, citra tidak terbaca, dan duplikasi berkas identik. Manifest mencatat ID, kelas, split, dan SHA-256 setiap citra. Training dan evaluasi memeriksa manifest; test untuk evaluasi harus cocok dengan split yang direkam saat training. Pemeriksaan ini tidak mendeteksi semua citra hampir identik, sehingga kualitas koleksi tetap perlu diperiksa visual.

Output training default:

```text
models/hand_gesture_model.keras
models/best_model.keras
models/class_names.json
models/training_history.json
models/training_config.json
models/split_manifest.json
models/logs/
```

Model akhir otomatis dimuat saat membuka kamera di Sistem Kendali. Jika model sudah diganti, tutup lalu buka kembali kamera. Untuk eksperimen baru, gunakan folder baru agar hasil lama tidak tertimpa:

```powershell
python scripts/train.py --output models/eksperimen_02 --epochs 40 --fine-tune-epochs 15
python scripts/evaluate.py --model models/eksperimen_02/hand_gesture_model.keras --output outputs/evaluation_02
```

GUI menggunakan lokasi default. Untuk memakai eksperimen lain di GUI, sesuaikan `MODEL_PATH` di konfigurasi dan muat laporan dari folder eksperimen sesuai alur yang tersedia; jangan memindahkan model tanpa metadata kelasnya. Menu Evaluasi saat ini membaca `outputs/evaluation`.

## 8. Rancangan pengujian model

Model dipilih berdasarkan validation. Testing hanya digunakan untuk evaluasi akhir. Dataset test pada protokol ini berisi 1.200 citra, bukan seluruh 6.000. Setiap kelas memiliki 200 citra test; setiap partisipan test memiliki 600 citra.

Laporkan:

- Accuracy keseluruhan pada 1.200 citra test.
- Precision, recall, F1, dan support untuk setiap kelas; macro average memberi bobot setara pada kelas.
- Confusion matrix 6×6 dan analisis kelas yang tertukar.
- Accuracy dan classification report untuk masing-masing partisipan test.
- Grafik training/validation, epoch terpilih, seed, komposisi split, versi model, dan konfigurasi.

Output tersedia di `outputs/evaluation`: `evaluation.json`, `classification_report.txt`, `confusion_matrix.png`, `per_class.json`, `per_participant.json`, dan `predictions.csv`. Prediksi offline memakai argmax, sedangkan penolakan confidence/stabilitas diuji pada sistem real-time. Jangan menyamakan accuracy klasifikasi dengan keberhasilan kendali musik.

Dengan hanya dua partisipan test, kesimpulan generalisasi terbatas pada sampel tersebut. Banyak citra dari dua orang tidak sama dengan banyak orang independen; laporkan batas tersebut dalam penulisan.

## 9. Rancangan pengujian fungsional real-time

Gunakan sesi baru setelah model dan threshold dikunci. Protokol praktis: 10 pengulangan × 6 gesture untuk setiap partisipan. Jika seluruh 10 orang ikut, total 600 percobaan; laporkan 120 percobaan dari dua partisipan test sebagai kelompok belum dilihat dan 480 lainnya sebagai kelompok pernah dipakai training/validation. Jangan menggabungkan semuanya menjadi klaim generalisasi orang baru.

Sebelum tiap percobaan, reset kondisi pemutar, tunggu cooldown, dan lepaskan tangan. Untuk Play/Pause tentukan apakah kondisi awal Playing atau Paused/Stopped. Untuk Stop pastikan musik sedang diputar. Untuk Volume +/- mulai dari 50%, bukan pada batas 0/100%. Untuk Berikutnya/Sebelumnya siapkan minimal dua lagu dan catat indeks awal/tujuan.

Tetapkan batas waktu keberhasilan sebelum uji, misalnya tiga detik setelah pose target selesai dibentuk. Angka ini adalah usulan protokol, bukan hasil pengukuran. Acak urutan gesture dalam setiap sesi agar urutan yang berulang tidak mendominasi hasil.

Template pencatatan:

| ID | Kelompok | Sesi | Gesture target | Ulangan | Kondisi awal media | Aksi diharapkan | Aksi teramati | Berhasil | Waktu respons (ms) | Catatan |
| --- | --- | --- | --- | ---: | --- | --- | --- | --- | ---: | --- |
| P01 | Test | S02 | Open Palm | 1 | Stopped, lagu 1 | Playing, lagu 1 | Diisi saat uji | Ya/Tidak | Diisi saat uji | |

Keberhasilan = aksi yang tepat terjadi tepat satu kali dalam batas waktu. Tidak ada aksi, aksi salah, atau aksi berulang dihitung gagal. Ukur waktu dari pose target terbentuk hingga perubahan status media yang sesuai, misalnya lewat rekaman layar/kamera dengan basis waktu yang sama. Waktu inferensi CNN saja bukan waktu respons keseluruhan sistem.

Ringkas success rate per gesture dan per partisipan, jumlah aksi salah, timeout, serta median dan rentang/kuartil waktu respons untuk percobaan berhasil. Catat tingkat frame kamera/perangkat yang digunakan.

Uji kondisi negatif secara terpisah: tidak ada tangan selama interval tetap, confidence rendah, gesture berubah-ubah, gesture ditahan lama, kamera terputus, belum ada MP3, file rusak, dan tombol manual. Laporkan jumlah aksi tak diharapkan per durasi, bukan sebagai accuracy enam kelas. Dataset enam kelas belum memiliki kelas `unknown`, sehingga confidence threshold tidak menjamin semua pose di luar enam kelas ditolak.

## 10. Status kesiapan

UI, identitas partisipan, preprocessing, split, training, evaluasi, dan pemutar internal tersedia untuk verifikasi/pilot. Sebelum pengambilan 6.000 citra, lakukan pilot kecil pada kamera yang akan dipakai: pastikan frame asli tersimpan utuh, bounding box mencakup tangan, hasil ROI preprocessing tidak memotong jari, identitas benar, dan pose keenam kelas jelas.

Dataset penelitian dan model terlatih belum tersedia pada awal revisi ini. Karena itu belum ada angka accuracy, latensi real-time, atau keberhasilan gesture dengan tangan nyata yang dapat diklaim. Setelah pilot berhasil, rancangan layar dapat menggunakan screenshot revisi; hasil penelitian harus diisi dari training dan pengujian aktual.

Referensi implementasi pemutar: [QMediaPlayer Qt for Python](https://doc.qt.io/qtforpython-6/PySide6/QtMultimedia/QMediaPlayer.html).
