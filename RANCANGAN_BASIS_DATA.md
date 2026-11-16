# Rancangan Basis Data — Hand Gesture Controller

Dokumen ini adalah bahan bab "Rancangan Basis Data" untuk skripsi. Isinya disusun
mengacu pada implementasi aktual proyek (`src/dataset`, `src/evaluation`,
`src/training`, `src/control`), bukan rancangan ideal yang tidak ada kodenya.

---

## 1. Kondisi Implementasi Sebenarnya

Aplikasi ini **tidak memakai DBMS (MySQL/PostgreSQL/SQLite)**. Semua data
penelitian dan konfigurasi disimpan pada media penyimpanan berupa berkas dengan
format berikut.

| Jenis Data | Lokasi Penyimpanan | Format | Pengakses |
| --- | --- | --- | --- |
| Citra mentah hasil rekaman | `dataset/<ID>/<kelas>/` | JPEG per berkas | `src/dataset/capture_dataset.py` |
| Citra hasil preprocessing (ROI 224×224) | `data/splits/{train,val,test}/<kelas>/` | JPEG per berkas | `src/preprocessing/dataset_preprocessor.py` |
| Manifest pembagian data | `data/splits/split_manifest.json` | JSON | `src/dataset/participant_split.py` |
| Metadata kelas model | `models/class_names.json` | JSON | `src/training/train_model.py`, `src/inference/predictor.py` |
| Riwayat epoch pelatihan | `models/training_history.json`, `models/logs/*.csv` | JSON & CSV | `src/training/train_model.py` |
| Konfigurasi pelatihan | `models/training_config.json` | JSON | `scripts/train.py` |
| Laporan evaluasi | `outputs/evaluation/evaluation.json` | JSON | `src/evaluation/evaluate_model.py` |
| Metrik per kelas | `outputs/evaluation/per_class.json` | JSON | `src/evaluation/evaluate_model.py` |
| Metrik per partisipan | `outputs/evaluation/per_participant.json` | JSON | `src/evaluation/evaluate_model.py` |
| Prediksi per citra | `outputs/evaluation/predictions.csv` | CSV | `src/evaluation/evaluate_model.py` |
| Pemetaan gesture → perintah | `config/gesture_commands.json` | JSON | `src/control/command_mapper.py` |
| Log aktivitas aplikasi | `outputs/logs/app.log` | Teks | `src/utils/logger.py` |

Secara klasifikasi, penyimpanan ini termasuk **basis data non-relasional berbasis
berkas (document store / file-based store)**: tidak ada skema tetap, tidak ada
constraint integritas referensial yang dipaksa mesin, dan konsistensi dicek
sendiri oleh kode (checksum SHA-256 manifest, pemeriksaan duplikasi, validasi
konsistensi label model).

Untuk keperluan bab perancangan, struktur data di atas dimodelkan ulang sebagai
**basis data relasional** berikut. Model ini 1:1 dengan berkas yang sudah
dipakai, sehingga tidak mengubah apa pun pada aplikasi dan tetap dapat
dimplementasikan di MySQL/PostgreSQL/SQLite bila diwajibkan.

**Pernyataan yang aman dipakai di skripsi:**

> Aplikasi ini menggunakan basis data non-relasional berbasis berkas (JSON, CSV,
> dan direktori citra) untuk seluruh persistensi data penelitian dan konfigurasi.
>bab ini menyajikan rancangan basis data relasional yang memodelkan kembali
> seluruh entitas data yang telah diimplementasikan, disertai diagram kelas,
> Logical Record Structure (LRS), dan spesifikasi tabel. Rancangan ini bersifat
> superset dari implementasi berkas sehingga tetap konsisten dengan aplikasi.

---

## 2. Kebutuhan Data

Dari alur kerja aplikasi (pengambilan data → preprocessing → split →
pelatihan → evaluasi → inferensi real-time → kendali pemutar MP3), data yang
perlu disimpan dikelompokkan sebagai berikut.

1. **Data master.** Partisipan penelitian dan kelas gesture yang diklasifikasikan.
2. **Data transaksi/penelitian.** Citra rekaman beserta hasil preprocessing,
   pembagian split, dan hasil pengenalan.
3. **Data proses.** Konfigurasi pelatihan dan riwayat epoch.
4. **Data keluaran.** Metrik evaluasi, baik agregat maupun per citra.
5. **Data konfigurasi aplikasi.** Pemetaan gesture ke perintah, parameter
   ambang sistem, dan daftar lagu.
6. **Data jejak audit.** Log aktivitas untuk penelusuran error.

---

## 3. Diagram Kelas

Diagram kelas berikut memakai notasi UML dan memodelkan **entitas basis data
sebagai kelas domain**. Atribut bertanda `«PK»` adalah primary key, `«FK»`
adalah foreign key, dan `«ID»` adalah atribut turunan (derived) yang dihitung
dari data lain, bukan disimpan.

### 3.1 Source (PlantUML)

```plantuml
@startuml
skinparam classAttributeIconSize 0
hide circle

class Partisipan {
  «PK» id_partisipan : char(3)
  nama : varchar(100)
  jenis_tangan : varchar(20)
  device_kamera : varchar(50)
  catatan : varchar(255)
}

class KelasGesture {
  «PK» id_kelas : int
  «UQ» nama_kelas : varchar(20)
  «UQ» label_index : int
  deskripsi : varchar(100)
}

class Split {
  «PK» id_split : int
  «UQ» nama_split : varchar(10)
  protokol : varchar(50)
  seed : int
  target_per_kelas : int
}

class PembagianPartisipan {
  «PK, FK» id_partisipan : char(3)
  «FK» id_split : int
  tanggal_pembagian : date
}

class Citra {
  «PK» id_citra : bigint
  «FK» id_partisipan : char(3)
  «FK» id_kelas : int
  «FK» id_split : int
  «FK» id_sesi : int
  nama_berkas : varchar(255)
  path_mentah : varchar(255)
  path_split : varchar(255)
  sha256_mentah : char(64)
  sha256_split : char(64)
  bbox_x1 : int
  bbox_y1 : int
  bbox_x2 : int
  bbox_y2 : int
  ukuran_lebar : int
  ukuran_tinggi : int
  waktu_rekam : timestamp
  tervalidasi : boolean
}

class SesiPengambilan {
  «PK» id_sesi : int
  «FK» id_partisipan : char(3)
  «FK» id_kelas : int
  device_kamera : varchar(50)
  pencahayaan : varchar(100)
  latar_belakang : varchar(100)
  jumlah_target : int
  waktu_mulai : timestamp
  waktu_selesai : timestamp
}

class Model {
  «PK» id_model : int
  nama_model : varchar(100)
  path_model : varchar(255)
  arsitektur : varchar(50)
  total_parameter : int
  epoch_transfer_learning : int
  epoch_fine_tuning : int
  learning_rate : decimal(10,6)
  batch_size : int
  seed : int
  tanggal_latih : timestamp
}

class RiwayatPelatihan {
  «PK» id_riwayat : bigint
  «FK» id_model : int
  tahap : varchar(20)
  epoch : int
  nilai_loss : decimal(10,6)
  nilai_accuracy : decimal(10,6)
  nilai_val_loss : decimal(10,6)
  nilai_val_accuracy : decimal(10,6)
  learning_rate : decimal(12,8)
}

class Evaluasi {
  «PK» id_evaluasi : int
  «FK» id_model : int
  «FK» id_split : int
  jumlah_uji : int
  nilai_accuracy : decimal(10,6)
  nilai_precision : decimal(10,6)
  nilai_recall : decimal(10,6)
  nilai_f1 : decimal(10,6)
  tanggal_evaluasi : timestamp
}

class MetrikKelas {
  «PK» id_metrik_kelas : int
  «FK» id_evaluasi : int
  «FK» id_kelas : int
  nilai_precision : decimal(10,6)
  nilai_recall : decimal(10,6)
  nilai_f1 : decimal(10,6)
  nilai_accuracy : decimal(10,6)
  support : int
}

class MetrikPartisipan {
  «PK» id_metrik_peserta : int
  «FK» id_evaluasi : int
  «FK» id_partisipan : char(3)
  jumlah_sampel : int
  nilai_accuracy : decimal(10,6)
}

class Prediksi {
  «PK» id_prediksi : bigint
  «FK» id_evaluasi : int
  «FK» id_citra : bigint
  «FK» id_kelas_aktual : int
  «FK» id_kelas_prediksi : int
  confidence : decimal(10,6)
  benar : boolean
}

class Perintah {
  «PK» id_perintah : int
  «UQ» kode_perintah : varchar(30)
  nama_indonesia : varchar(50)
  target : varchar(30)
}

class PetaPerintah {
  «PK, FK» id_kelas : int
  «FK» id_perintah : int
}

class MediaLagu {
  «PK» id_lagu : int
  judul : varchar(255)
  path_berkas : varchar(512)
  durasi_detik : int
  urutan : int
}

class ParameterSistem {
  «PK» nama_parameter : varchar(40)
  nilai : varchar(100)
  tipe : varchar(20)
  deskripsi : varchar(255)
}

class LogAktivitas {
  «PK» id_log : bigint
  waktu : timestamp
  level : varchar(10)
  pesan : text
}

Partisipan "1" -- "0..*" SesiPengambilan
SesiPengambilan "1" -- "0..*" Citra : menghasilkan
Partisipan "1" -- "0..*" Citra : memiliki
KelasGesture "1" -- "0..*" Citra : dikategorikan
Split "1" -- "0..*" Citra : dialokasikan
Partisipan "1" -- "0..1" PembagianPartisipan
Split "1" -- "0..*" PembagianPartisipan
Model "1" -- "0..*" RiwayatPelatihan
Model "1" -- "0..*" Evaluasi
Split "1" -- "0..*" Evaluasi
Evaluasi "1" -- "0..*" MetrikKelas
KelasGesture "1" -- "0..*" MetrikKelas
Evaluasi "1" -- "0..*" MetrikPartisipan
Partisipan "1" -- "0..*" MetrikPartisipan
Evaluasi "1" -- "0..*" Prediksi
Citra "1" -- "0..*" Prediksi
KelasGesture "1" -- "0..*" Prediksi : aktual
KelasGesture "1" -- "0..*" Prediksi : prediksi
KelasGesture "1" -- "1" PetaPerintah : dipetakan
Perintah "1" -- "0..*" PetaPerintah
@enduml
```

### 3.2 Keterangan relasi (untuk paragraf penjelasan skripsi)

| Relasi | Kardinalitas | Makna |
| --- | --- | --- |
| Partisipan → Citra | 1 : M | Satu partisipan menyumbang banyak citra pada setiap kelas gesture. |
| KelasGesture → Citra | 1 : M | Satu kelas gesture memiliki banyak citra. |
| Split → Citra | 1 : M | Setiap citra dialokasikan ke tepat satu split (train/val/test). |
| SesiPengambilan → Citra | 1 : M | Citra dihasilkan dalam satu sesi rekaman yang tercatat kondisi pencahayaan dan kamera. |
| Partisipan → PembagianPartisipan → Split | 1 : 1 pada level partisipan | Seluruh citra satu partisipan terkunci pada satu split untuk mencegah kebocoran data antar split. |
| Model → RiwayatPelatihan | 1 : M | Satu eksperimen model memiliki banyak baris riwayat epoch. |
| Model → Evaluasi | 1 : M | Model dapat dievaluasi berkali-kali pada split berbeda. |
| Evaluasi → MetrikKelas / MetrikPartisipan | 1 : M | Rincian metrik per kelas dan per partisipan. |
| Evaluasi → Prediksi | 1 : M | Prediksi per citra test. |
| Citra → Prediksi | 1 : M | Satu citra test memiliki satu baris prediksi per evaluasi. |
| KelasGesture → PetaPerintah → Perintah | M : 1 | Setiap kelas gesture dipetakan ke tepat satu perintah aplikasi. |

---

## 4. Logical Record Structure (LRS)

LRS berikut memuat seluruh struktur record logis dengan penandaan primary key
(PK) dan foreign key (FK). Notasi relasi: `1` = satu, `M` = banyak.

### 4.1 Relasi antar tabel (PlantUML)

```plantuml
@startuml
hide circle
skinparam classAttributeIconSize 0

entity Partisipan {
  id_partisipan <<PK>>
  nama
  jenis_tangan
  device_kamera
  catatan
}

entity KelasGesture {
  id_kelas <<PK>>
  nama_kelas <<UQ>>
  label_index <<UQ>>
  deskripsi
}

entity Split {
  id_split <<PK>>
  nama_split <<UQ>>
  protokol
  seed
  target_per_kelas
}

entity PembagianPartisipan {
  id_partisipan <<PK,FK>>
  id_split <<FK>>
  tanggal_pembagian
}

entity SesiPengambilan {
  id_sesi <<PK>>
  id_partisipan <<FK>>
  id_kelas <<FK>>
  device_kamera
  pencahayaan
  latar_belakang
  jumlah_target
  waktu_mulai
  waktu_selesai
}

entity Citra {
  id_citra <<PK>>
  id_partisipan <<FK>>
  id_kelas <<FK>>
  id_split <<FK>>
  id_sesi <<FK>>
  nama_berkas
  path_mentah
  path_split
  sha256_mentah
  sha256_split
  bbox_x1
  bbox_y1
  bbox_x2
  bbox_y2
  ukuran_lebar
  ukuran_tinggi
  waktu_rekam
  tervalidasi
}

entity Model {
  id_model <<PK>>
  nama_model
  path_model
  arsitektur
  total_parameter
  epoch_transfer_learning
  epoch_fine_tuning
  learning_rate
  batch_size
  seed
  tanggal_latih
}

entity RiwayatPelatihan {
  id_riwayat <<PK>>
  id_model <<FK>>
  tahap
  epoch
  nilai_loss
  nilai_accuracy
  nilai_val_loss
  nilai_val_accuracy
  learning_rate
}

entity Evaluasi {
  id_evaluasi <<PK>>
  id_model <<FK>>
  id_split <<FK>>
  jumlah_uji
  nilai_accuracy
  nilai_precision
  nilai_recall
  nilai_f1
  tanggal_evaluasi
}

entity MetrikKelas {
  id_metrik_kelas <<PK>>
  id_evaluasi <<FK>>
  id_kelas <<FK>>
  nilai_precision
  nilai_recall
  nilai_f1
  nilai_accuracy
  support
}

entity MetrikPartisipan {
  id_metrik_peserta <<PK>>
  id_evaluasi <<FK>>
  id_partisipan <<FK>>
  jumlah_sampel
  nilai_accuracy
}

entity Prediksi {
  id_prediksi <<PK>>
  id_evaluasi <<FK>>
  id_citra <<FK>>
  id_kelas_aktual <<FK>>
  id_kelas_prediksi <<FK>>
  confidence
  benar
}

entity Perintah {
  id_perintah <<PK>>
  kode_perintah <<UQ>>
  nama_indonesia
  target
}

entity PetaPerintah {
  id_kelas <<PK,FK>>
  id_perintah <<FK>>
}

entity MediaLagu {
  id_lagu <<PK>>
  judul
  path_berkas
  durasi_detik
  urutan
}

entity ParameterSistem {
  nama_parameter <<PK>>
  nilai
  tipe
  deskripsi
}

entity LogAktivitas {
  id_log <<PK>>
  waktu
  level
  pesan
}

Partisipan ||--o{ SesiPengambilan
Partisipan ||--o{ Citra
Partisipan ||--o| PembagianPartisipan
Partisipan ||--o{ MetrikPartisipan
KelasGesture ||--o{ Citra
KelasGesture ||--o{ MetrikKelas
KelasGesture ||--o{ Prediksi
KelasGesture ||--|| PetaPerintah
Split ||--o{ Citra
Split ||--o{ PembagianPartisipan
Split ||--o{ Evaluasi
SesiPengambilan ||--o{ Citra
Model ||--o{ RiwayatPelatihan
Model ||--o{ Evaluasi
Evaluasi ||--o{ MetrikKelas
Evaluasi ||--o{ MetrikPartisipan
Evaluasi ||--o{ Prediksi
Citra ||--o{ Prediksi
Perintah ||--o{ PetaPerintah
@enduml
```

### 4.2 Aturan integritas referensial

| Aturan | Penerapan |
| --- | --- |
| Referential integrity | `id_partisipan`, `id_kelas`, `id_split`, `id_model`, `id_evaluasi`, `id_sesi`, `id_citra` pada tabel anak harus selalu merujuk nilai yang ada pada tabel induk. Implementasi berkas menjamin ini lewat `verify_split_manifest()`. |
| Uniqueness | `nama_kelas` dan `label_index` unik; `nama_split` unik; `kode_perintah` unik; `nama_parameter` sebagai PK. |
| Domain | `nilai_accuracy`, `nilai_precision`, `nilai_recall`, `nilai_f1` pada rentang 0–1; `confidence` pada rentang 0–1; `epoch` ≥ 1. |
| Exclusion antar split | Satu partisipan hanya boleh berada pada satu split. Dijamin `PembagianPartisipan.id_partisipan` sebagai PK dan proses pengacakan ber-seed. |
| Integritas media | `sha256_mentah` dan `sha256_split` berformat SHA-256 sepanjang 64 karakter heksadesimal; nilai ini yang dipakai aplikasi untuk mendeteksi duplikasi dan perubahan berkas. |

---

## 5. Spesifikasi Basis Data

### 5.1 Tabel `partisipan`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_partisipan | CHAR | 3 | PK | Not null, unik | Kode partisipan P01–P10, diserialkan dalam nama berkas citra |
| 2 | nama | VARCHAR | 100 | | Not null | Nama subjek penelitian (anonim bila perlu) |
| 3 | jenis_tangan | VARCHAR | 20 | | Default 'kanan' | Tangan yang digunakan saat rekaman |
| 4 | device_kamera | VARCHAR | 50 | | | Nama/deskripsi kamera yang dipakai |
| 5 | catatan | VARCHAR | 255 | | | Catatan kondisi pengambilan |

**Kunci primer:** `id_partisipan`. **Relasi:** induk tabel `citra`, `sesi_pengambilan`, `pembagian_partisipan`, `metrik_partisipan`.

### 5.2 Tabel `kelas_gesture`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_kelas | INT | - | PK | Auto increment | Identitas kelas |
| 2 | nama_kelas | VARCHAR | 20 | UQ | Not null | open_palm, fist, thumb_up, thumb_down, two_fingers, one_finger |
| 3 | label_index | INT | - | UQ | Not null, 0–5 | Urutan index pada layer output softmax (6 neuron) |
| 4 | deskripsi | VARCHAR | 100 | | | Deskripsi pose tangan |

**Kunci primer:** `id_kelas`. **Relasi:** induk tabel `citra`, `metrik_kelas`, `prediksi`, `peta_perintah`.

### 5.3 Tabel `split`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_split | INT | - | PK | Auto increment | Identitas pembagian |
| 2 | nama_split | VARCHAR | 10 | UQ | Not null | train, val, test |
| 3 | protokol | VARCHAR | 50 | | | participant_holdout_6_2_2 |
| 4 | seed | INT | - | | Not null, default 42 | Benih pengacakan pembagian |
| 5 | target_per_kelas | INT | - | | Default 100 | Target citra per kelas per partisipan |

**Kunci primer:** `id_split`. **Relasi:** induk tabel `citra`, `pembagian_partisipan`, `evaluasi`.

### 5.4 Tabel `pembagian_partisipan`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_partisipan | CHAR | 3 | PK, FK | → partisipan.id_partisipan | Partisipan yang dibagi |
| 2 | id_split | INT | - | FK | → split.id_split | Split tempat partisipan dikunci |
| 3 | tanggal_pembagian | DATE | - | | | Tanggal pembagian dibuat |

**Kunci primer:** `id_partisipan` (satu partisipan hanya satu split). **Relasi:** anak tabel `split`, `partisipan`.

### 5.5 Tabel `sesi_pengambilan`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_sesi | INT | - | PK | Auto increment | Identitas sesi rekaman |
| 2 | id_partisipan | CHAR | 3 | FK | → partisipan.id_partisipan | Partisipan penemu sesi |
| 3 | id_kelas | INT | - | FK | → kelas_gesture.id_kelas | Kelas yang direkam |
| 4 | device_kamera | VARCHAR | 50 | | | Kamera yang digunakan |
| 5 | pencahayaan | VARCHAR | 100 | | | Kondisi pencahayaan |
| 6 | latar_belakang | VARCHAR | 100 | | | Latar belakang penanda |
| 7 | jumlah_target | INT | - | | Default 100 | Target citra sesi |
| 8 | waktu_mulai | TIMESTAMP | - | | | Awal rekaman |
| 9 | waktu_selesai | TIMESTAMP | - | | | Akhir rekaman |

**Kunci primer:** `id_sesi`. **Relasi:** induk tabel `citra`.

### 5.6 Tabel `citra`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_citra | BIGINT | - | PK | Auto increment | Identitas citra |
| 2 | id_partisipan | CHAR | 3 | FK | → partisipan.id_partisipan | pemilik citra |
| 3 | id_kelas | INT | - | FK | → kelas_gesture.id_kelas | label gesture |
| 4 | id_split | INT | - | FK | → split.id_split | alokasi split |
| 5 | id_sesi | INT | - | FK | → sesi_pengambilan.id_sesi | sesi asal |
| 6 | nama_berkas | VARCHAR | 255 | | Not null | Contoh: P01_open_palm_01.jpg |
| 7 | path_mentah | VARCHAR | 255 | | | Lokasi frame asli mirror sebelum ROI |
| 8 | path_split | VARCHAR | 255 | | | Lokasi citra ROI 224×224 pada folder split |
| 9 | sha256_mentah | CHAR | 64 | | Format heksadesimal | Checksum berkas asli, dasar deteksi duplikasi |
| 10 | sha256_split | CHAR | 64 | | Format heksadesimal | Checksum citra hasil preprocessing |
| 11 | bbox_x1 | INT | - | | ≥ 0 | Koordinat kiri atas ROI |
| 12 | bbox_y1 | INT | - | | ≥ 0 | Koordinat kiri atas ROI |
| 13 | bbox_x2 | INT | - | | > bbox_x1 | Koordinat kanan bawah ROI |
| 14 | bbox_y2 | INT | - | | > bbox_y1 | Koordinat kanan bawah ROI |
| 15 | ukuran_lebar | INT | - | | > 0 | Lebar citra asli (640) |
| 16 | ukuran_tinggi | INT | - | | > 0 | Tinggi citra asli (480) |
| 17 | waktu_rekam | TIMESTAMP | - | | | Waktu citra diambil |
| 18 | tervalidasi | BOOLEAN | - | | Default true | Citra lolos pemeriksaan jumlah dan duplikasi |

**Kunci primer:** `id_citra`. **Relasi:** anak tabel `prediksi`. **Catatan:** jumlah baris rencana = 10 partisipan × 6 kelas × 100 citra = **6.000 baris**.

### 5.7 Tabel `model`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_model | INT | - | PK | Auto increment | Identitas eksperimen |
| 2 | nama_model | VARCHAR | 100 | | Not null | Nama folder eksperimen |
| 3 | path_model | VARCHAR | 255 | | | Lokasi berkas .keras |
| 4 | arsitektur | VARCHAR | 50 | | Default 'MobileNetV3Small' | Arsitektur CNN |
| 5 | total_parameter | INT | - | | Default 1013750 | Jumlah parameter model |
| 6 | epoch_transfer_learning | INT | - | | ≥ 1 | Maksimum epoch tahap transfer learning |
| 7 | epoch_fine_tuning | INT | - | | ≥ 0 | Maksimum epoch tahap fine-tuning |
| 8 | learning_rate | DECIMAL | (10,6) | | > 0 | 0.001 / 0.0001 |
| 9 | batch_size | INT | - | | Default 32 | Ukuran batch |
| 10 | seed | INT | - | | Default 42 | Benih inisialisasi |
| 11 | tanggal_latih | TIMESTAMP | - | | | Waktu pelatihan selesai |

**Kunci primer:** `id_model`. **Relasi:** induk tabel `riwayat_pelatihan`, `evaluasi`.

### 5.8 Tabel `riwayat_pelatihan`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_riwayat | BIGINT | - | PK | Auto increment | Identitas baris riwayat |
| 2 | id_model | INT | - | FK | → model.id_model | Model pemilik riwayat |
| 3 | tahap | VARCHAR | 20 | | Not null | transfer_learning / fine_tune |
| 4 | epoch | INT | - | Not null | ≥ 1 | Nomor epoch |
| 5 | nilai_loss | DECIMAL | (10,6) | | ≥ 0 | Loss training |
| 6 | nilai_accuracy | DECIMAL | (10,6) | | 0–1 | Accuracy training |
| 7 | nilai_val_loss | DECIMAL | (10,6) | | ≥ 0 | Loss validasi |
| 8 | nilai_val_accuracy | DECIMAL | (10,6) | | 0–1 | Accuracy validasi, dasar ModelCheckpoint |
| 9 | learning_rate | DECIMAL | (12,8) | | > 0 | Learning rate pada epoch tersebut |

**Kunci primer:** `id_riwayat`. **Relasi:** anak tabel `model`.

### 5.9 Tabel `evaluasi`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_evaluasi | INT | - | PK | Auto increment | Identifikasi evaluasi |
| 2 | id_model | INT | - | FK | → model.id_model | Model yang dievaluasi |
| 3 | id_split | INT | - | FK | → split.id_split | Split uji |
| 4 | jumlah_uji | INT | - | | > 0 | Jumlah citra uji (1.200 pada split test) |
| 5 | nilai_accuracy | DECIMAL | (10,6) | | 0–1 | Accuracy keseluruhan |
| 6 | nilai_precision | DECIMAL | (10,6) | | 0–1 | Precision macro average |
| 7 | nilai_recall | DECIMAL | (10,6) | | 0–1 | Recall macro average |
| 8 | nilai_f1 | DECIMAL | (10,6) | | 0–1 | F1-score macro average |
| 9 | tanggal_evaluasi | TIMESTAMP | - | | | Waktu evaluasi |

**Kunci primer:** `id_evaluasi`. **Relasi:** induk tabel `metrik_kelas`, `metrik_partisipan`, `prediksi`.

### 5.10 Tabel `metrik_kelas`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_metrik_kelas | INT | - | PK | Auto increment | Identitas baris metrik |
| 2 | id_evaluasi | INT | - | FK | → evaluasi.id_evaluasi | Evaluasi asal |
| 3 | id_kelas | INT | - | FK | → kelas_gesture.id_kelas | Kelas yang diukur |
| 4 | nilai_precision | DECIMAL | (10,6) | | 0–1 | Precision kelas |
| 5 | nilai_recall | DECIMAL | (10,6) | | 0–1 | Recall kelas |
| 6 | nilai_f1 | DECIMAL | (10,6) | | 0–1 | F1 kelas |
| 7 | nilai_accuracy | DECIMAL | (10,6) | | 0–1 | Accuracy kelas |
| 8 | support | INT | - | | ≥ 0 | Jumlah citra kelas pada split uji |

**Kunci primer:** `id_metrik_kelas`. **Relasi:** anak tabel `evaluasi`, `kelas_gesture`.

### 5.11 Tabel `metrik_partisipan`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_metrik_peserta | INT | - | PK | Auto increment | Identitas baris metrik |
| 2 | id_evaluasi | INT | - | FK | → evaluasi.id_evaluasi | Evaluasi asal |
| 3 | id_partisipan | CHAR | 3 | FK | → partisipan.id_partisipan | Partisipan yang diukur |
| 4 | jumlah_sampel | INT | - | | ≥ 0 | Jumlah citra uji partisipan tersebut |
| 5 | nilai_accuracy | DECIMAL | (10,6) | | 0–1 | Accuracy per partisipan |

**Kunci primer:** `id_metrik_peserta`. **Relasi:** anak tabel `evaluasi`, `partisipan`.

### 5.12 Tabel `prediksi`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_prediksi | BIGINT | - | PK | Auto increment | Identitas prediksi |
| 2 | id_evaluasi | INT | - | FK | → evaluasi.id_evaluasi | Evaluasi asal |
| 3 | id_citra | BIGINT | - | FK | → citra.id_citra | Citra uji |
| 4 | id_kelas_aktual | INT | - | FK | → kelas_gesture.id_kelas | Label ground truth |
| 5 | id_kelas_prediksi | INT | - | FK | → kelas_gesture.id_kelas | Label hasil prediksi argmax |
| 6 | confidence | DECIMAL | (10,6) | | 0–1 | Probabilitas kelas prediksi |
| 7 | benar | BOOLEAN | - | | | 1 bila id_kelas_aktual = id_kelas_prediksi |

**Kunci primer:** `id_prediksi`. **Relasi:** anak tabel `evaluasi`, `citra`, `kelas_gesture`.

### 5.13 Tabel `perintah`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_perintah | INT | - | PK | Auto increment | Identitas perintah |
| 2 | kode_perintah | VARCHAR | 30 | UQ | Not null | play_pause, stop, volume_up, volume_down, next, previous |
| 3 | nama_indonesia | VARCHAR | 50 | | | Putar/Jeda, Stop, Volume +10, Volume −10, Lagu berikutnya, Lagu sebelumnya |
| 4 | target | VARCHAR | 30 | | | media_internal (QMediaPlayer) |

**Kunci primer:** `id_perintah`. **Relasi:** induk tabel `peta_perintah`.

### 5.14 Tabel `peta_perintah`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_kelas | INT | - | PK, FK | → kelas_gesture.id_kelas | Kelas gesture |
| 2 | id_perintah | INT | - | FK | → perintah.id_perintah | Perintah yang dipicu |

**Kunci primer:** `id_kelas`. **Relasi:** anak tabel `kelas_gesture`, `perintah`.

### 5.15 Tabel `media_lagu`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_lagu | INT | - | PK | Auto increment | Identitas lagu |
| 2 | judul | VARCHAR | 255 | | Not null | Nama berkas MP3 |
| 3 | path_berkas | VARCHAR | 512 | | Not null | Lokasi absolut berkas |
| 4 | durasi_detik | INT | - | | ≥ 0 | Durasi dari QMediaPlayer |
| 5 | urutan | INT | - | | ≥ 0 | Posisi dalam playlist |

**Kunci primer:** `id_lagu`. **Relasi:** tabel mandiri.

### 5.16 Tabel `parameter_sistem`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | nama_parameter | VARCHAR | 40 | PK | Not null | Nama parameter |
| 2 | nilai | VARCHAR | 100 | | Not null | Nilai parameter |
| 3 | tipe | VARCHAR | 20 | | | int / float / bool / string |
| 4 | deskripsi | VARCHAR | 255 | | | Keterangan fungsi |

Isi standar: `confidence_threshold` = 0.80, `stable_frames` = 5,
`command_cooldown` = 1.5, `image_size` = 224×224, `capture_target` = 100,
`capture_margin` = 50, `auto_capture_interval_ms` = 100, `split_seed` = 42.

### 5.17 Tabel `log_aktivitas`

| No | Atribut | Tipe Data | Panjang | Kunci | Constraint | Keterangan |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | id_log | BIGINT | - | PK | Auto increment | Identitas baris log |
| 2 | waktu | TIMESTAMP | - | | Not null | Waktu pencatatan |
| 3 | level | VARCHAR | 10 | | Not null | INFO / WARNING / ERROR |
| 4 | pesan | TEXT | - | | | Isi pesan log |

**Kunci primer:** `id_log`. **Relasi:** tabel mandiri.

---

## 6. Pemetaan Tabel ke Berkas Implementasi

| Tabel rancangan | Sumber data aktual di kode |
| --- | --- |
| `partisipan` | `config/config.py` → `PARTICIPANT_IDS`; nama berkas citra |
| `kelas_gesture` | `config/config.py` → `GESTURE_CLASSES`; `models/class_names.json` |
| `split`, `pembagian_partisipan`, `citra` | `data/splits/split_manifest.json` (kunci `protocol`, `seed`, `participants`, `files[]` berisi `participant`, `gesture`, `split`, `source_file`, `file`, `source_sha256`, `bbox`, `original_size`, `sha256`) |
| `model` | `models/training_config.json`; `models/*.keras` |
| `riwayat_pelatihan` | `models/training_history.json`; `models/logs/*.csv` |
| `evaluasi` | `outputs/evaluation/evaluation.json` |
| `metrik_kelas` | `outputs/evaluation/per_class.json` |
| `metrik_partisipan` | `outputs/evaluation/per_participant.json` |
| `prediksi` | `outputs/evaluation/predictions.csv` |
| `perintah`, `peta_perintah` | `config/gesture_commands.json` |
| `media_lagu` | `MusicPlayer.tracks` pada `src/control/music_player.py` |
| `parameter_sistem` | `config/config.py` |
| `log_aktivitas` | `outputs/logs/app.log` |

---

## 7. DDL (MySQL 8 / MariaDB) — Lampiran Opsional

```sql
CREATE TABLE partisipan (
  id_partisipan CHAR(3) PRIMARY KEY,
  nama VARCHAR(100) NOT NULL,
  jenis_tangan VARCHAR(20) DEFAULT 'kanan',
  device_kamera VARCHAR(50),
  catatan VARCHAR(255)
) ENGINE=InnoDB;

CREATE TABLE kelas_gesture (
  id_kelas INT AUTO_INCREMENT PRIMARY KEY,
  nama_kelas VARCHAR(20) NOT NULL UNIQUE,
  label_index INT NOT NULL UNIQUE,
  deskripsi VARCHAR(100)
) ENGINE=InnoDB;

CREATE TABLE split (
  id_split INT AUTO_INCREMENT PRIMARY KEY,
  nama_split VARCHAR(10) NOT NULL UNIQUE,
  protokol VARCHAR(50),
  seed INT NOT NULL DEFAULT 42,
  target_per_kelas INT DEFAULT 100
) ENGINE=InnoDB;

CREATE TABLE pembagian_partisipan (
  id_partisipan CHAR(3) PRIMARY KEY,
  id_split INT NOT NULL,
  tanggal_pembagian DATE,
  CONSTRAINT fk_pp_partisipan FOREIGN KEY (id_partisipan)
    REFERENCES partisipan(id_partisipan) ON UPDATE CASCADE ON DELETE CASCADE,
  CONSTRAINT fk_pp_split FOREIGN KEY (id_split)
    REFERENCES split(id_split) ON UPDATE CASCADE
) ENGINE=InnoDB;

CREATE TABLE sesi_pengambilan (
  id_sesi INT AUTO_INCREMENT PRIMARY KEY,
  id_partisipan CHAR(3) NOT NULL,
  id_kelas INT NOT NULL,
  device_kamera VARCHAR(50),
  pencahayaan VARCHAR(100),
  latar_belakang VARCHAR(100),
  jumlah_target INT DEFAULT 100,
  waktu_mulai TIMESTAMP NULL,
  waktu_selesai TIMESTAMP NULL,
  CONSTRAINT fk_sp_partisipan FOREIGN KEY (id_partisipan) REFERENCES partisipan(id_partisipan),
  CONSTRAINT fk_sp_kelas FOREIGN KEY (id_kelas) REFERENCES kelas_gesture(id_kelas)
) ENGINE=InnoDB;

CREATE TABLE citra (
  id_citra BIGINT AUTO_INCREMENT PRIMARY KEY,
  id_partisipan CHAR(3) NOT NULL,
  id_kelas INT NOT NULL,
  id_split INT NOT NULL,
  id_sesi INT NOT NULL,
  nama_berkas VARCHAR(255) NOT NULL,
  path_mentah VARCHAR(255),
  path_split VARCHAR(255),
  sha256_mentah CHAR(64),
  sha256_split CHAR(64),
  bbox_x1 INT, bbox_y1 INT, bbox_x2 INT, bbox_y2 INT,
  ukuran_lebar INT, ukuran_tinggi INT,
  waktu_rekam TIMESTAMP NULL,
  tervalidasi BOOLEAN DEFAULT TRUE,
  INDEX idx_citra_peserta (id_partisipan, id_kelas, id_split),
  CONSTRAINT fk_c_partisipan FOREIGN KEY (id_partisipan) REFERENCES partisipan(id_partisipan),
  CONSTRAINT fk_c_kelas FOREIGN KEY (id_kelas) REFERENCES kelas_gesture(id_kelas),
  CONSTRAINT fk_c_split FOREIGN KEY (id_split) REFERENCES split(id_split),
  CONSTRAINT fk_c_sesi FOREIGN KEY (id_sesi) REFERENCES sesi_pengambilan(id_sesi)
) ENGINE=InnoDB;

CREATE TABLE model (
  id_model INT AUTO_INCREMENT PRIMARY KEY,
  nama_model VARCHAR(100) NOT NULL,
  path_model VARCHAR(255),
  arsitektur VARCHAR(50) DEFAULT 'MobileNetV3Small',
  total_parameter INT DEFAULT 1013750,
  epoch_transfer_learning INT DEFAULT 30,
  epoch_fine_tuning INT DEFAULT 15,
  learning_rate DECIMAL(10,6) DEFAULT 0.001000,
  batch_size INT DEFAULT 32,
  seed INT DEFAULT 42,
  tanggal_latih TIMESTAMP NULL
) ENGINE=InnoDB;

CREATE TABLE riwayat_pelatihan (
  id_riwayat BIGINT AUTO_INCREMENT PRIMARY KEY,
  id_model INT NOT NULL,
  tahap VARCHAR(20) NOT NULL,
  epoch INT NOT NULL,
  nilai_loss DECIMAL(10,6),
  nilai_accuracy DECIMAL(10,6),
  nilai_val_loss DECIMAL(10,6),
  nilai_val_accuracy DECIMAL(10,6),
  learning_rate DECIMAL(12,8),
  CONSTRAINT fk_rp_model FOREIGN KEY (id_model) REFERENCES model(id_model)
) ENGINE=InnoDB;

CREATE TABLE evaluasi (
  id_evaluasi INT AUTO_INCREMENT PRIMARY KEY,
  id_model INT NOT NULL,
  id_split INT NOT NULL,
  jumlah_uji INT NOT NULL,
  nilai_accuracy DECIMAL(10,6),
  nilai_precision DECIMAL(10,6),
  nilai_recall DECIMAL(10,6),
  nilai_f1 DECIMAL(10,6),
  tanggal_evaluasi TIMESTAMP NULL,
  CONSTRAINT fk_e_model FOREIGN KEY (id_model) REFERENCES model(id_model),
  CONSTRAINT fk_e_split FOREIGN KEY (id_split) REFERENCES split(id_split)
) ENGINE=InnoDB;

CREATE TABLE metrik_kelas (
  id_metrik_kelas INT AUTO_INCREMENT PRIMARY KEY,
  id_evaluasi INT NOT NULL,
  id_kelas INT NOT NULL,
  nilai_precision DECIMAL(10,6),
  nilai_recall DECIMAL(10,6),
  nilai_f1 DECIMAL(10,6),
  nilai_accuracy DECIMAL(10,6),
  support INT DEFAULT 0,
  CONSTRAINT fk_mk_evaluasi FOREIGN KEY (id_evaluasi) REFERENCES evaluasi(id_evaluasi),
  CONSTRAINT fk_mk_kelas FOREIGN KEY (id_kelas) REFERENCES kelas_gesture(id_kelas)
) ENGINE=InnoDB;

CREATE TABLE metrik_partisipan (
  id_metrik_peserta INT AUTO_INCREMENT PRIMARY KEY,
  id_evaluasi INT NOT NULL,
  id_partisipan CHAR(3) NOT NULL,
  jumlah_sampel INT DEFAULT 0,
  nilai_accuracy DECIMAL(10,6),
  CONSTRAINT fk_mp_evaluasi FOREIGN KEY (id_evaluasi) REFERENCES evaluasi(id_evaluasi),
  CONSTRAINT fk_mp_partisipan FOREIGN KEY (id_partisipan) REFERENCES partisipan(id_partisipan)
) ENGINE=InnoDB;

CREATE TABLE prediksi (
  id_prediksi BIGINT AUTO_INCREMENT PRIMARY KEY,
  id_evaluasi INT NOT NULL,
  id_citra BIGINT NOT NULL,
  id_kelas_aktual INT NOT NULL,
  id_kelas_prediksi INT NOT NULL,
  confidence DECIMAL(10,6),
  benar BOOLEAN,
  CONSTRAINT fk_pr_evaluasi FOREIGN KEY (id_evaluasi) REFERENCES evaluasi(id_evaluasi),
  CONSTRAINT fk_pr_citra FOREIGN KEY (id_citra) REFERENCES citra(id_citra),
  CONSTRAINT fk_pr_aktual FOREIGN KEY (id_kelas_aktual) REFERENCES kelas_gesture(id_kelas),
  CONSTRAINT fk_pr_prediksi FOREIGN KEY (id_kelas_prediksi) REFERENCES kelas_gesture(id_kelas)
) ENGINE=InnoDB;

CREATE TABLE perintah (
  id_perintah INT AUTO_INCREMENT PRIMARY KEY,
  kode_perintah VARCHAR(30) NOT NULL UNIQUE,
  nama_indonesia VARCHAR(50),
  target VARCHAR(30) DEFAULT 'media_internal'
) ENGINE=InnoDB;

CREATE TABLE peta_perintah (
  id_kelas INT PRIMARY KEY,
  id_perintah INT NOT NULL,
  CONSTRAINT fk_pp_kelas FOREIGN KEY (id_kelas) REFERENCES kelas_gesture(id_kelas),
  CONSTRAINT fk_pp_perintah FOREIGN KEY (id_perintah) REFERENCES perintah(id_perintah)
) ENGINE=InnoDB;

CREATE TABLE media_lagu (
  id_lagu INT AUTO_INCREMENT PRIMARY KEY,
  judul VARCHAR(255) NOT NULL,
  path_berkas VARCHAR(512) NOT NULL,
  durasi_detik INT DEFAULT 0,
  urutan INT DEFAULT 0
) ENGINE=InnoDB;

CREATE TABLE parameter_sistem (
  nama_parameter VARCHAR(40) PRIMARY KEY,
  nilai VARCHAR(100) NOT NULL,
  tipe VARCHAR(20),
  deskripsi VARCHAR(255)
) ENGINE=InnoDB;

CREATE TABLE log_aktivitas (
  id_log BIGINT AUTO_INCREMENT PRIMARY KEY,
  waktu TIMESTAMP NOT NULL,
  level VARCHAR(10) NOT NULL,
  pesan TEXT
) ENGINE=InnoDB;
```

---

## 8. Catatan untuk Penulisan

1. **Jangan mengklaim aplikasi memakai MySQL/PostgreSQL.** Klaim yang benar:
   persistensi memakai berkas (JSON, CSV, direktori citra). Bab perancangan
   basis data memodelkan kembali entitas data tersebut secara relasional.
2. **Konsistensi data sudah dijaga oleh kode, bukan oleh DBMS.** Sebutkan tiga
   mekanisme: checksum SHA-256 pada manifest (`participant_split.py`),
   pencocokan metadata kelas model terhadap konfigurasi (`predictor.py`,
   `evaluate_model.py`), dan verifikasi ulang isi folder split terhadap
   manifest (`verify_split_manifest()`).
3. **Pemisahan data berbasis partisipan adalah constraint paling penting.**
   Aturan satu partisipan satu split harus disebut eksplisit karena itulah yang
   menjaga validitas klaim generalisasi ke subjek baru.
4. **Tabel `sesi_pengambilan`, `media_lagu`, dan `log_aktivitas`** adalah data
   pendukung operasional. Bila bab skripsi terlalu panjang, ketiga tabel
   boleh disajikan sebagai tabel tambahan dengan satu paragraf penjelasan,
   bukan dieliminasi karena tetap potensial dibutuhkan saat menjawab pertanyaan
   penguji tentang "¿data apa saja yang disimpan aplikasi?".
5. **Jangan menyebut LRS sebagai "ERD".** LRS menampilkan struktur record
   lengkap beserta PK/FK; ERD hanya menampilkan entitas dan relasi. Keduanya
   boleh ditampilkan, tetapi LRS-lah yang memuat daftar atribut.
