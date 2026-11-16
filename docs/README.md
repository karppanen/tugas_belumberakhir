# Rancangan Layar — Hand Gesture Controller (Tugas Akhir)

Dokumen ini berisi rancangan layar untuk aplikasi **Hand Gesture Controller**
(`app.py` / PySide6) yang terdiri dari 6 halaman sesuai fitur di
`gui/pages/`.

## Isi

| Berkas | Isi |
|---|---|
| `wireframe.html` | 6 wireframe low-fidelity (abu-abu + aksen teal), siap cetak ke PDF A4 landscape |
| `wireframe.pdf` | Hasil cetak wireframe (6 halaman A4 landscape) |
| `screens.html` | 6 rancangan layar high-fidelity (tema abu-abu terang), siap cetak ke PDF A4 landscape |
| `screens.pdf` | Hasil cetak rancangan layar (6 halaman A4 landscape) |
| `screens/05-sistem-kendali.html` | Versi single-screen Sistem Kendali (dipakai saat capture ke Figma) |
| `screens/06-tentang.html` | Versi single-screen Tentang (dipakai saat capture ke Figma) |
| `images/wireframe/*.jpg` | 6 wireframe (1280×820) tanpa caption, siap dipakai di laporan |
| `images/screens/*.jpg` | 6 rancangan layar high-fidelity (1280×820) tanpa caption |
| `images/menu/rancangan-menu.jpg` | Diagram hierarki rancangan menu (1600×1040), kotak putih, siap dipakai sebagai Gambar 3.x |

## Export JPG per layar

Setiap layar diekspor sebagai JPG 1280×820 **tanpa** judul/caption ("WF-03
xxx"), supaya bisa langsung disisipkan ke dokumen laporan.

```bash
# chrome/edge headless, tanpa perlu server
edge --headless=new --disable-gpu --hide-scrollbars --window-size=1280,820 \
     --screenshot=out.jpg "file:///D:/projects/hand_gesture/docs/wireframe.html?p=3&bare=1"
```

Parameter `?p=N` memilih satu layar, `&bare=1` menyembunyikan caption dan
margin (hasilnya pas 1280×820 tanpa padding).

## Cetak wireframe ke PDF

```bash
cd docs
python -m http.server 8778
# buka http://127.0.0.1:8778/wireframe.html lalu Print -> Save as PDF
```

Atau buka `docs/wireframe.html` langsung di browser dan pilih **Print → Save as PDF**
(sudah ada `@page A4 landscape`).

## Tampilan per halaman (untuk capture/export terpisah)

`wireframe.html` dan `screens.html` menerima parameter `?p=N` (N = 1..6) untuk
menampilkan hanya satu layar. Contoh: `http://127.0.0.1:8778/screens.html?p=3`.

## File Figma

https://www.figma.com/design/BuF9nKxK1JPvISlNwk5w3g

Struktur file:

- **01 Wireframe** — 6 wireframe low-fidelity: `WF-01 Beranda` s.d. `WF-06 Tentang`
- **02 Rancangan Layar** — 6 rancangan high-fidelity: `01 Beranda` s.d. `06 Tentang`
- **03 Design System** — 45 color token (2 collection: `HG/Tokens`, `HG/Wireframe`),
  15 text style, dan 9 component: Nav Item, Button, Metric Card, Badge,
  Select Field, Flow Step, Mapping Row, Camera Viewport, Info Row

Semua frame berukuran 1280×820 (sama seperti window aplikasi) dan memakai
variable token — tidak ada hex hardcoded.

> File lama `DKcFARggm9f3WLMavRv39a` (di team Starter) berisi hasil capture
> HTML yang terduplikasi. File tersebut bisa dihapus manual; gunakan file di
> atas sebagai deliverable.

## Catatan tema

Aplikasinya memakai PySide6 dengan tema gelap. Untuk keperluan dokumen TA,
rancangan layar dibuat dengan **tema abu-abu terang** agar mudah dicetak dan
dibaca pada laporan. Palet token Figma:

| Token | Nilai |
|---|---|
| `bg/app` | `#f4f6f9` |
| `bg/sidebar` | `#e9edf2` |
| `bg/panel` | `#ffffff` |
| `border/panel` | `#e3e9f0` |
| `text/primary` | `#16202e` |
| `text/muted` | `#69788c` |
| `accent/primary` | `#1f9e8c` |

Font pada file Figma memakai **Inter** karena *Segoe UI* (font aplikasi) tidak
tersedia di Figma. Struktur, proporsi, dan warna tetap mengikuti aplikasi.
