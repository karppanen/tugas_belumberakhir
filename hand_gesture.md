# Struktur Project Implementasi Hand Gesture Controller

> **Revisi 17 Oktober 2026:** acuan implementasi terbaru adalah [RANCANGAN_FINAL.md](RANCANGAN_FINAL.md). Revisi mencakup pemutar MP3 internal, tombol kendali di panel kanan, judul preprocessing di dalam panel, target 100 citra/kelas/partisipan, dan split berdasarkan partisipan (6 training, 2 validation, 2 testing). Bagian di bawah adalah rancangan awal; contoh 500 citra, split per citra, dan kendali melalui tombol media OS tidak lagi menjadi alur utama GUI.

## 1. Gambaran Umum

Project ini merupakan implementasi sistem klasifikasi *hand gesture* statis menggunakan *Convolutional Neural Network* (CNN) yang digunakan sebagai masukan untuk mengendalikan aplikasi berbasis kamera.

Alur utama sistem:

```text
Camera
  ↓
Hand Detection
  ↓
ROI / Crop Hand
  ↓
Preprocessing
  ↓
CNN Classification
  ↓
Gesture Prediction
  ↓
Gesture Validation
  ↓
Command Mapping
  ↓
Application Control
```

Teknologi utama yang digunakan:

* Python
* PySide6
* OpenCV
* MediaPipe Hand Landmarker
* TensorFlow / Keras
* MobileNetV3Small
* NumPy
* scikit-learn
* Matplotlib
* PyAutoGUI atau pynput

---

# 2. Struktur Direktori Project

```text
hand_gesture_controller/
│
├── app.py
├── requirements.txt
├── README.md
│
├── config/
│   ├── __init__.py
│   ├── config.py
│   └── gesture_commands.json
│
├── data/
│   ├── raw/
│   │   ├── open_palm/
│   │   ├── fist/
│   │   ├── thumb_up/
│   │   ├── thumb_down/
│   │   ├── two_fingers/
│   │   └── one_finger/
│   │
│   ├── processed/
│   │
│   └── splits/
│       ├── train/
│       ├── validation/
│       └── test/
│
├── models/
│   ├── hand_gesture_model.keras
│   ├── best_model.keras
│   ├── class_names.json
│   └── training_history.json
│
├── src/
│   ├── __init__.py
│   │
│   ├── dataset/
│   │   ├── __init__.py
│   │   ├── capture_dataset.py
│   │   ├── split_dataset.py
│   │   ├── dataset_loader.py
│   │   └── dataset_info.py
│   │
│   ├── preprocessing/
│   │   ├── __init__.py
│   │   ├── hand_detector.py
│   │   ├── roi_extractor.py
│   │   ├── image_processor.py
│   │   └── augmentation.py
│   │
│   ├── training/
│   │   ├── __init__.py
│   │   ├── build_model.py
│   │   ├── train_model.py
│   │   ├── fine_tune.py
│   │   └── callbacks.py
│   │
│   ├── evaluation/
│   │   ├── __init__.py
│   │   ├── evaluate_model.py
│   │   ├── metrics.py
│   │   ├── confusion_matrix.py
│   │   └── training_plot.py
│   │
│   ├── inference/
│   │   ├── __init__.py
│   │   ├── predictor.py
│   │   ├── gesture_buffer.py
│   │   ├── gesture_validator.py
│   │   └── realtime_engine.py
│   │
│   ├── control/
│   │   ├── __init__.py
│   │   ├── command_mapper.py
│   │   ├── application_controller.py
│   │   └── cooldown_manager.py
│   │
│   └── utils/
│       ├── __init__.py
│       ├── camera.py
│       ├── paths.py
│       ├── image_utils.py
│       ├── logger.py
│       └── helpers.py
│
├── gui/
│   ├── __init__.py
│   ├── main_window.py
│   │
│   ├── pages/
│   │   ├── __init__.py
│   │   ├── home_page.py
│   │   ├── dataset_page.py
│   │   ├── preprocessing_page.py
│   │   ├── evaluation_page.py
│   │   ├── controller_page.py
│   │   └── about_page.py
│   │
│   ├── widgets/
│   │   ├── __init__.py
│   │   ├── camera_widget.py
│   │   ├── metric_card.py
│   │   ├── image_viewer.py
│   │   ├── gesture_status.py
│   │   └── sidebar.py
│   │
│   └── resources/
│       ├── icons/
│       └── images/
│
├── outputs/
│   ├── evaluation/
│   │   ├── confusion_matrix.png
│   │   ├── classification_report.txt
│   │   └── evaluation.json
│   │
│   ├── training/
│   │   ├── accuracy_plot.png
│   │   ├── loss_plot.png
│   │   └── training_log.csv
│   │
│   └── screenshots/
│
├── tests/
│   ├── test_hand_detector.py
│   ├── test_preprocessing.py
│   ├── test_prediction.py
│   └── test_command_mapper.py
│
└── scripts/
    ├── collect_dataset.py
    ├── preprocess_dataset.py
    ├── train.py
    ├── evaluate.py
    └── run_camera_test.py
```

---

# 3. Penjelasan Bagian Project

## 3.1 `app.py`

File utama untuk menjalankan aplikasi PySide6.

Tugas utama:

* membuat `QApplication`
* memanggil `MainWindow`
* memuat konfigurasi aplikasi
* menjalankan event loop PySide6

Alur:

```text
app.py
   ↓
MainWindow
   ↓
PySide6 GUI
```

---

# 4. Config

## 4.1 `config/config.py`

Digunakan untuk menyimpan konfigurasi utama sistem.

Contoh konfigurasi:

```python
IMAGE_SIZE = (224, 224)

CONFIDENCE_THRESHOLD = 0.80

STABLE_FRAMES = 5

COMMAND_COOLDOWN = 1.5

CAMERA_INDEX = 0

MODEL_PATH = "models/hand_gesture_model.keras"
```

Nilai tersebut bukan nilai final penelitian.

Nilai seperti:

* `CONFIDENCE_THRESHOLD`
* `STABLE_FRAMES`
* `COMMAND_COOLDOWN`

perlu diuji ketika implementasi sistem dilakukan.

---

## 4.2 `gesture_commands.json`

Digunakan untuk menyimpan pemetaan gesture ke perintah aplikasi.

Contoh:

```json
{
    "open_palm": "play_pause",
    "fist": "stop",
    "thumb_up": "volume_up",
    "thumb_down": "volume_down",
    "two_fingers": "next",
    "one_finger": "previous"
}
```

Dengan pemisahan ini, mapping gesture dapat diubah tanpa mengubah kode utama.

---

# 5. Dataset

## 5.1 `data/raw/`

Berisi citra asli hasil pengumpulan dataset.

Struktur:

```text
raw/
├── open_palm/
├── fist/
├── thumb_up/
├── thumb_down/
├── two_fingers/
└── one_finger/
```

Setiap folder mewakili satu kelas gesture.

Contoh:

```text
thumb_up/
├── thumb_up_001.jpg
├── thumb_up_002.jpg
├── thumb_up_003.jpg
└── ...
```

---

## 5.2 `capture_dataset.py`

Digunakan untuk mengambil dataset dari kamera.

Alur:

```text
Webcam
  ↓
MediaPipe
  ↓
Hand Detection
  ↓
Bounding Box
  ↓
ROI Hand
  ↓
Save Image
```

Fungsi utama:

```python
capture_frame()
detect_hand()
extract_roi()
save_image()
```

Program dapat menampilkan:

```text
Class    : thumb_up
Captured : 125 / 500
```

---

## 5.3 `split_dataset.py`

Digunakan untuk membagi dataset menjadi:

```text
Training
Validation
Testing
```

Contoh pembagian:

```text
70% Training
15% Validation
15% Testing
```

atau:

```text
80% Training
10% Validation
10% Testing
```

Persentase final ditentukan pada metodologi penelitian.

Yang penting adalah data dari masing-masing kelas tetap proporsional.

---

## 5.4 `dataset_loader.py`

Digunakan untuk membaca dataset dan mengubahnya menjadi input yang dapat digunakan TensorFlow/Keras.

Fungsi:

```python
load_train_dataset()
load_validation_dataset()
load_test_dataset()
```

---

# 6. Preprocessing

## 6.1 `hand_detector.py`

Berisi implementasi MediaPipe Hand Landmarker.

Tugas:

```text
Input Frame
    ↓
Hand Detection
    ↓
Hand Landmark
    ↓
Bounding Box
```

MediaPipe dalam penelitian ini hanya digunakan untuk:

* mendeteksi tangan
* menentukan lokasi tangan
* membantu menentukan ROI

MediaPipe tidak digunakan sebagai metode utama klasifikasi gesture.

---

## 6.2 `roi_extractor.py`

Digunakan untuk mengambil bagian citra yang mengandung tangan.

Contoh:

```text
Original Frame

+----------------------------+
|                            |
|       +------------+       |
|       |    HAND    |       |
|       +------------+       |
|                            |
+----------------------------+

            ↓

ROI

+------------+
|    HAND    |
+------------+
```

Dapat diberikan sedikit margin agar bagian tangan tidak terpotong.

---

## 6.3 `image_processor.py`

Digunakan untuk preprocessing citra.

Tahapan yang dapat digunakan:

```text
ROI
 ↓
Resize
 ↓
Convert Format
 ↓
Normalization
 ↓
CNN Input
```

Contoh ukuran input:

```text
224 × 224 × 3
```

Ukuran final disesuaikan dengan model CNN yang digunakan.

---

## 6.4 `augmentation.py`

Augmentasi hanya dilakukan pada data training.

Contoh:

* rotasi kecil
* zoom
* translation
* brightness adjustment

Contoh:

```text
Original
   ↓
Random Rotation
   ↓
Random Zoom
   ↓
Random Translation
```

Augmentasi tidak digunakan pada:

```text
Validation
Testing
Real-Time Inference
```

---

# 7. Training Model

## 7.1 `build_model.py`

Digunakan untuk membuat model CNN.

Jika menggunakan MobileNetV3Small:

```text
Input Image
     ↓
MobileNetV3Small
Pre-trained Model
     ↓
Feature Extraction
     ↓
Global Average Pooling
     ↓
Dropout
     ↓
Dense
     ↓
Output Classes
```

Contoh:

```text
224 × 224 × 3
      ↓
MobileNetV3Small
      ↓
GlobalAveragePooling2D
      ↓
Dropout
      ↓
Dense
      ↓
Softmax
      ↓
6 Gesture Classes
```

---

# 8. Transfer Learning

## 8.1 Tahap Awal

Model dasar menggunakan bobot pretrained.

Contoh:

```python
MobileNetV3Small(
    weights="imagenet",
    include_top=False
)
```

Lapisan dasar dibekukan:

```text
Pretrained Layers
      ↓
    Freeze
      ↓
Train Classification Head
```

Yang dilatih terlebih dahulu:

```text
Global Average Pooling
Dropout
Dense
Output
```

---

# 9. Fine-Tuning

## 9.1 `fine_tune.py`

Jika hasil transfer learning masih dapat ditingkatkan, dilakukan fine-tuning.

Alur:

```text
Load Best Transfer Learning Model
            ↓
Unfreeze Several Final Layers
            ↓
Use Smaller Learning Rate
            ↓
Train Again
            ↓
Evaluate
```

Contoh konsep:

```text
Learning Rate Transfer Learning
        0.001

              ↓

Learning Rate Fine-Tuning
        0.00001
```

Nilai final harus berdasarkan eksperimen.

---

# 10. Callback Training

## 10.1 `callbacks.py`

Dapat menggunakan:

```text
ModelCheckpoint
EarlyStopping
ReduceLROnPlateau
CSVLogger
```

### ModelCheckpoint

Menyimpan model terbaik.

### EarlyStopping

Menghentikan training apabila performa validasi tidak membaik.

### ReduceLROnPlateau

Mengurangi *learning rate* ketika performa berhenti meningkat.

---

# 11. Evaluasi Model

## 11.1 `evaluate_model.py`

Melakukan evaluasi menggunakan dataset testing.

Output utama:

```text
Accuracy
Precision
Recall
F1-Score
Confusion Matrix
```

---

## 11.2 `metrics.py`

Menghitung:

```text
Accuracy
Precision
Recall
F1-Score
```

Untuk klasifikasi multikelas dapat digunakan:

```text
Macro Precision
Macro Recall
Macro F1-Score
```

---

## 11.3 `confusion_matrix.py`

Menghasilkan visualisasi:

```text
                    Predicted
             A    B    C    D    E    F

Actual A    95    2    1    0    1    1
       B     1   97    0    1    1    0
       C     0    1   98    1    0    0
       ...
```

Output:

```text
outputs/evaluation/confusion_matrix.png
```

---

# 12. Training History

## 12.1 `training_plot.py`

Menghasilkan grafik:

### Training Accuracy

```text
Accuracy
   ↑
1.0|                    ______
   |                ___/
   |            ___/
   |        ___/
   |_______/
   +--------------------------→ Epoch
```

### Training Loss

```text
Loss
 ↑
 |
 |\
 | \
 |  \
 |   \____
 |
 +----------------------------→ Epoch
```

---

# 13. Model Final

Setelah training selesai:

```text
models/
├── hand_gesture_model.keras
├── class_names.json
└── training_history.json
```

Model tersebut yang dimuat oleh aplikasi PySide6.

GUI tidak melakukan training.

---

# 14. Real-Time Inference

## 14.1 `predictor.py`

Digunakan untuk melakukan prediksi terhadap ROI tangan.

Alur:

```text
ROI
 ↓
Resize
 ↓
Normalize
 ↓
CNN
 ↓
Class Probability
 ↓
Gesture
```

Output:

```python
{
    "gesture": "thumb_up",
    "confidence": 0.964
}
```

---

# 15. Gesture Buffer

## 15.1 `gesture_buffer.py`

Prediksi tidak langsung menjalankan command.

Contoh prediksi setiap frame:

```text
Frame 1 → Thumb Up
Frame 2 → Thumb Up
Frame 3 → Thumb Up
Frame 4 → Thumb Up
Frame 5 → Thumb Up
```

Setelah stabil:

```text
Gesture = Thumb Up
Status  = Valid
```

Jika:

```text
Frame 1 → Thumb Up
Frame 2 → Fist
Frame 3 → Thumb Up
Frame 4 → Open Palm
```

gesture tidak dijalankan.

---

# 16. Gesture Validator

## 16.1 `gesture_validator.py`

Terdapat tiga pemeriksaan utama.

### Confidence Threshold

Contoh:

```text
Prediction : Thumb Up
Confidence : 0.96
Threshold  : 0.80

0.96 >= 0.80
→ VALID
```

### Stable Frame

Contoh:

```text
Required Stable Frames = 5
```

Gesture harus sama minimal selama beberapa frame.

### Cooldown

Misalnya:

```text
Thumb Up
    ↓
Volume Up
    ↓
Cooldown 1.5 second
```

Tujuannya agar:

```text
Volume Up
Volume Up
Volume Up
Volume Up
```

tidak dieksekusi setiap frame.

---

# 17. Real-Time Engine

## 17.1 `realtime_engine.py`

Merupakan penghubung seluruh proses real-time.

```text
Camera
  ↓
MediaPipe
  ↓
ROI
  ↓
Preprocessing
  ↓
CNN Prediction
  ↓
Confidence Check
  ↓
Stable Frame
  ↓
Cooldown
  ↓
Command Mapper
  ↓
Application Controller
```

---

# 18. Command Mapping

## 18.1 `command_mapper.py`

Digunakan untuk menerjemahkan gesture menjadi command.

Contoh:

```python
COMMAND_MAP = {
    "open_palm": "play_pause",
    "fist": "stop",
    "thumb_up": "volume_up",
    "thumb_down": "volume_down",
    "two_fingers": "next",
    "one_finger": "previous"
}
```

---

# 19. Application Controller

## 19.1 `application_controller.py`

Menjalankan command yang telah divalidasi.

Contoh:

```text
Gesture
  ↓
Thumb Up
  ↓
Command Mapper
  ↓
volume_up
  ↓
Application Controller
  ↓
Volume +
```

Library yang dapat digunakan:

```text
pyautogui
```

atau:

```text
pynput
```

Pemilihan library dapat disesuaikan dengan kebutuhan implementasi.

---

# 20. GUI PySide6

Struktur menu:

```text
Main Window
│
├── Beranda
├── Dataset
├── Preprocessing
├── Evaluasi
├── Sistem Kendali
└── Tentang
```

---

# 21. Menu Beranda

File:

```text
gui/pages/home_page.py
```

Isi:

```text
Nama Sistem

Hand Gesture Controller

Model
MobileNetV3Small

Jumlah Gesture
6 Classes

Metode
Convolutional Neural Network
```

Dapat ditambahkan diagram sederhana:

```text
Camera → Hand Detection → CNN → Gesture → Command
```

---

# 22. Menu Dataset

File:

```text
gui/pages/dataset_page.py
```

Menampilkan:

```text
Dataset Summary

Open Palm       500 Images
Fist            500 Images
Thumb Up        500 Images
Thumb Down      500 Images
Two Fingers     500 Images
One Finger      500 Images
```

Kemudian tampilkan beberapa contoh citra.

```text
+----------+ +----------+ +----------+
| Image 1  | | Image 2  | | Image 3  |
+----------+ +----------+ +----------+
```

---

# 23. Menu Preprocessing

File:

```text
gui/pages/preprocessing_page.py
```

Tampilan:

```text
Original Image
      ↓
Hand Detection
      ↓
ROI
      ↓
Resize
      ↓
Normalized Image
```

Contoh GUI:

```text
+----------------+      +----------------+
| Original Image |      | Detected Hand  |
+----------------+      +----------------+

+----------------+      +----------------+
| ROI / Crop     |      | Final Input    |
+----------------+      +----------------+
```

Tujuannya memperlihatkan proses preprocessing secara visual.

---

# 24. Menu Evaluasi

File:

```text
gui/pages/evaluation_page.py
```

Tampilan:

```text
+---------------+
|   Accuracy    |
|     96.5%     |
+---------------+

+---------------+
|   Precision   |
|     96.3%     |
+---------------+

+---------------+
|    Recall     |
|     96.1%     |
+---------------+

+---------------+
|   F1-Score    |
|     96.2%     |
+---------------+
```

Kemudian:

```text
Confusion Matrix
```

ditampilkan menggunakan gambar hasil evaluasi.

---

# 25. Menu Sistem Kendali

File:

```text
gui/pages/controller_page.py
```

Merupakan halaman utama aplikasi.

Desain sederhana:

```text
+------------------------------------------------+
|                                                |
|                 CAMERA PREVIEW                 |
|                                                |
|                  +---------+                   |
|                  |  HAND   |                   |
|                  +---------+                   |
|                                                |
+------------------------------------------------+

Gesture       : Thumb Up
Confidence    : 96.40%
Status        : Stable
Command       : Volume Up
Controller    : Active
```

Tombol:

```text
[ Start Camera ]

[ Start Controller ]

[ Stop Controller ]
```

---

# 26. Menu Tentang

File:

```text
gui/pages/about_page.py
```

Dapat menampilkan:

```text
Hand Gesture Controller

Metode:
Convolutional Neural Network

Framework:
Python
PySide6
TensorFlow
MediaPipe
OpenCV
```

---

# 27. Camera Utility

## `utils/camera.py`

Mengelola kamera.

Fungsi:

```python
open_camera()
read_frame()
release_camera()
```

Tujuannya agar akses webcam tidak tersebar di berbagai file.

---

# 28. Logger

## `utils/logger.py`

Digunakan untuk mencatat aktivitas aplikasi.

Contoh:

```text
18:03:12 Camera Started
18:03:16 Gesture Detected: Thumb Up
18:03:16 Command Executed: Volume Up
18:03:20 Gesture Detected: Open Palm
18:03:20 Command Executed: Play/Pause
```

Logger berguna ketika melakukan pengujian sistem.

---

# 29. Testing

Folder:

```text
tests/
```

### `test_hand_detector.py`

Menguji deteksi tangan.

### `test_preprocessing.py`

Menguji resize, ROI, dan normalisasi.

### `test_prediction.py`

Menguji apakah model dapat menghasilkan prediksi.

### `test_command_mapper.py`

Menguji:

```text
Thumb Up → Volume Up
```

dan mapping lainnya.

---

# 30. Script Eksekusi

Untuk mempermudah pengembangan dibuat folder:

```text
scripts/
```

## Collect Dataset

```bash
python scripts/collect_dataset.py
```

## Preprocessing

```bash
python scripts/preprocess_dataset.py
```

## Training

```bash
python scripts/train.py
```

## Evaluasi

```bash
python scripts/evaluate.py
```

## Test Webcam

```bash
python scripts/run_camera_test.py
```

## Menjalankan GUI

```bash
python app.py
```

---

# 31. Workflow Pengembangan

Urutan pengerjaan sistem disarankan sebagai berikut.

```text
1. Menentukan Gesture
        ↓
2. Membuat Dataset Capture
        ↓
3. Mengumpulkan Dataset
        ↓
4. Menentukan ROI Tangan
        ↓
5. Preprocessing
        ↓
6. Membagi Dataset
        ↓
7. Membangun CNN
        ↓
8. Transfer Learning
        ↓
9. Evaluasi
        ↓
10. Fine-Tuning
        ↓
11. Menentukan Model Terbaik
        ↓
12. Real-Time Prediction
        ↓
13. Gesture Validation
        ↓
14. Command Mapping
        ↓
15. Application Control
        ↓
16. Integrasi PySide6
        ↓
17. Pengujian Sistem
```

---

# 32. Arsitektur Sistem Penelitian

Secara umum sistem dapat dibagi menjadi tiga subsistem.

## A. Training System

```text
Dataset
   ↓
Preprocessing
   ↓
Data Augmentation
   ↓
Train / Validation / Test
   ↓
CNN / MobileNetV3Small
   ↓
Transfer Learning
   ↓
Fine-Tuning
   ↓
Evaluation
   ↓
Final Model
```

---

## B. Recognition System

```text
Camera
   ↓
MediaPipe Hand Landmarker
   ↓
Hand ROI
   ↓
Preprocessing
   ↓
CNN
   ↓
Gesture
   ↓
Confidence
```

---

## C. Control System

```text
Gesture
   ↓
Confidence Threshold
   ↓
Stable Frame
   ↓
Cooldown
   ↓
Command Mapping
   ↓
Application Control
```

---

# 33. Alur Sistem Keseluruhan

```text
                     TRAINING
                         │
                         ▼
                 Hand Gesture Dataset
                         │
                         ▼
                   Preprocessing
                         │
                         ▼
                       CNN
                         │
                         ▼
                    Final Model
                         │
                         │
─────────────────────────┼────────────────────────
                         │
                         ▼
                     REAL-TIME
                         │
                       Camera
                         │
                         ▼
              MediaPipe Hand Detection
                         │
                         ▼
                      Hand ROI
                         │
                         ▼
                   Preprocessing
                         │
                         ▼
                    CNN Model
                         │
                         ▼
               Gesture + Confidence
                         │
                         ▼
               Gesture Validation
                         │
                         ▼
                  Command Mapping
                         │
                         ▼
                Application Control
```

---

# 34. Fitur Minimum yang Harus Selesai

Untuk menjaga scope TA agar tidak terlalu besar, fitur minimum yang harus berhasil adalah:

1. Kamera dapat mengambil citra tangan.
2. MediaPipe dapat mendeteksi tangan.
3. ROI tangan dapat diperoleh.
4. Dataset dapat dikumpulkan.
5. Dataset dapat dibagi menjadi training, validation, dan testing.
6. CNN dapat dilatih.
7. Model menghasilkan hasil evaluasi.
8. Confusion matrix dapat dihasilkan.
9. Model dapat digunakan untuk prediksi real-time.
10. Gesture dapat dikenali bersama nilai confidence.
11. Sistem dapat memvalidasi gesture berdasarkan beberapa frame.
12. Sistem memiliki mekanisme cooldown.
13. Gesture dapat dipetakan menjadi command.
14. Command dapat menjalankan fungsi aplikasi.
15. PySide6 dapat menampilkan sistem secara real-time.

---

# 35. Fitur yang Tidak Wajib

Agar penelitian tidak melebar, fitur berikut tidak wajib:

* login pengguna,
* database pengguna,
* cloud server,
* sistem akun,
* training dari GUI,
* pengaturan dataset dari GUI secara kompleks,
* gesture dinamis,
* tracking trajectory tangan,
* speech recognition,
* web server,
* mobile application.

Fokus tetap pada:

```text
Static Hand Gesture
        +
CNN Classification
        +
Real-Time Application Control
```

---

# 36. Hasil Akhir Project

Project akhir diharapkan menghasilkan tiga komponen utama.

### 1. Model CNN

```text
hand_gesture_model.keras
```

### 2. Aplikasi Desktop

```text
Hand Gesture Controller
```

berbasis PySide6.

### 3. Sistem Kendali

```text
Gesture
   ↓
Prediction
   ↓
Command
   ↓
Application Action
```

Dengan demikian, hasil penelitian tidak hanya berupa model klasifikasi CNN, tetapi juga implementasi model tersebut ke dalam sistem kendali aplikasi berbasis kamera.
