<div align="center">

# CipherDesk
### RSA Multimedia Security — Web & Desktop

**Aplikasi enkripsi dan dekripsi berkas multimedia dengan antarmuka web dan desktop yang konsisten.**

Python · Flask · pywebview · RSA-OAEP · AES-256-GCM

</div>

---

## Ringkasan Proyek

**CipherDesk** adalah prototipe aplikasi kriptografi berbasis Python untuk melindungi dokumen dan berkas multimedia. Pengguna dapat menjalankannya melalui **browser web lokal** atau **jendela desktop**. Keduanya menggunakan antarmuka yang sama dengan tema pastel pink, sage green, dan beige, serta mesin kriptografi yang sama.

Aplikasi mendukung **pemrosesan beberapa file dalam satu batch**, menampilkan status masing-masing file dan durasi pemrosesan. File keluaran dikemas dalam ZIP agar dapat diunduh dan dikelola dengan mudah.

> **Ruang lingkup:** aplikasi ini ditujukan untuk demonstrasi dan pengembangan akademik. Server Flask hanya boleh digunakan di komputer lokal; aplikasi belum disiapkan sebagai layanan internet publik.

## Dua Mode Akses

| Aspek | Web | Desktop GUI |
|---|---|---|
| Cara membuka | Browser Chrome/Edge | Jendela aplikasi melalui `pywebview` |
| Program utama | `server.py` | `desktop_launcher.py` |
| Antarmuka | HTML, CSS, JavaScript | **Antarmuka web yang sama**, ditampilkan dalam jendela desktop |
| Backend | Flask + Python | Flask + Python, berjalan di loopback lokal |
| Fitur enkripsi/dekripsi | Sama | Sama |
| Perlu internet untuk penggunaan lokal | Tidak | Tidak |

**Penting:** desktop ini bukan implementasi Tkinter terpisah. Launcher menyematkan aplikasi web di dalam jendela desktop sehingga desain dan fitur tetap konsisten.

## Fitur Utama

- **Dashboard:** ringkasan teknologi, kategori file, serta navigasi fitur.
- **Generator kunci RSA:** membuat pasangan `public.pem` dan `private.pem` dengan RSA 3072-bit; private key dilindungi password.
- **Enkripsi batch:** memproses 1–10 file dan menghasilkan berkas terenkripsi `.rsmedia`.
- **Dekripsi batch:** mengembalikan file menggunakan private key dan password yang benar.
- **Pengukuran waktu:** durasi pemrosesan per file dan total batch, beserta jumlah berhasil/gagal.
- **Pengunduhan hasil:** ZIP berisi folder `hasil/` dan `ringkasan.json`.
- **Riwayat sesi pada antarmuka:** aktivitas selama sesi, bukan basis data riwayat permanen.
- **Verifikasi integritas:** AES-GCM memverifikasi authentication tag saat dekripsi.

### Format yang Didukung

| Kategori | Ekstensi |
|---|---|
| Dokumen | `.pdf`, `.doc`, `.docx` |
| Gambar | `.jpg`, `.jpeg`, `.png`, `.gif`, `.bmp`, `.webp` |
| Audio | `.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a` |
| Video | `.mp4`, `.mov`, `.mkv`, `.avi`, `.webm` |
| Teks dan data | `.txt`, `.csv`, `.json` |

**Batas default aplikasi web:** maksimal **10 file per batch**, masing-masing **10 MiB** (10.485.760 byte). File yang lebih besar memerlukan perubahan konfigurasi dan pengujian ulang. Batas tersebut bukan batas intrinsik algoritma RSA/AES.

## Teknologi dan Cara Kerja

| Komponen | Teknologi | Fungsi |
|---|---|---|
| Backend | Python, Flask | API lokal, validasi file, pengemasan hasil |
| Frontend | HTML, CSS, JavaScript | Dashboard, pemilihan file, status proses |
| Desktop wrapper | pywebview | Menampilkan antarmuka web di jendela desktop |
| Kriptografi asimetris | RSA-OAEP SHA-256, 3072 bit | Melindungi kunci sesi AES |
| Kriptografi simetris | AES-256-GCM | Mengenkripsi isi file dan memverifikasi autentikasi |
| Verifikasi tambahan | SHA-256 | Membandingkan integritas file asli dan hasil dekripsi |

CipherDesk menggunakan **enkripsi hibrida**, bukan RSA langsung untuk keseluruhan isi multimedia:

```text
ENKRIPSI
File asli + public key RSA
        |
        v
Buat kunci sesi AES acak
        |
        +--> AES-256-GCM mengenkripsi isi file
        |
        +--> RSA-OAEP mengenkripsi kunci sesi AES
        |
        v
File .rsmedia -> ZIP hasil batch

DEKRIPSI
File .rsmedia + private key RSA + password
        |
        v
RSA-OAEP memulihkan kunci sesi AES
        |
        v
AES-GCM memverifikasi tag dan mendekripsi file
        |
        v
File asli dipulihkan -> ZIP hasil batch
```

Format `.rsmedia` menggunakan format internal `RSMEDIA1` dan ditujukan agar kompatibel dengan keluaran aplikasi RSA Multimedia sebelumnya.

## Persyaratan Sistem

- Windows 10/11 (alur contoh menggunakan PowerShell dan VSCode).
- Python 3 dengan versi yang kompatibel dengan dependensi pada `requirements.txt`.
- VSCode atau terminal Python lainnya.
- Browser modern untuk mode web.
- Paket `pywebview` dan komponen WebView yang sesuai pada Windows untuk mode desktop.

## Instalasi di VSCode

1. Buka folder proyek **`RSA_Multimedia_Web_dan_GUI`** melalui **File → Open Folder** di VSCode.
2. Buka **Terminal → New Terminal**.
3. Buat environment jika belum ada dan instal dependensi:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install pywebview
```

Jika `.venv` sudah tersedia dan dependensi sudah terpasang, langkah instalasi tidak perlu diulang.

### Mode A — Jalankan Web

```powershell
.\.venv\Scripts\python.exe server.py
```

Buka **http://127.0.0.1:5000** di Chrome atau Edge. Biarkan terminal server tetap berjalan. Tekan `Ctrl+C` saat ingin menghentikannya.

### Mode B — Jalankan Desktop GUI

Hentikan `server.py` terlebih dahulu bila sedang berjalan, lalu jalankan:

```powershell
.\.venv\Scripts\python.exe desktop_launcher.py
```

Launcher akan menjalankan server Flask lokal di port yang tersedia dan membuka **jendela desktop CipherDesk** dengan antarmuka yang sama seperti web. Untuk penggunaan biasa, **cukup pilih salah satu mode**.

> Penggunaan Web dan Desktop berbeda cara membukanya, bukan berbeda algoritma atau kemampuan aplikasi.

## Panduan Penggunaan

### 1. Membuat Pasangan Kunci

1. Buka halaman **RSA Key**.
2. Masukkan password private key minimal 8 karakter.
3. Buat pasangan kunci dan unduh ZIP yang berisi `public.pem` dan `private.pem`.
4. Ekstrak dan simpan kedua file di lokasi aman, **di luar repository publik**.

### 2. Enkripsi Banyak File

1. Buka halaman **Enkripsi File**.
2. Pilih beberapa file sekaligus, maksimal 10 file dengan batas 10 MiB per file.
3. Masukkan `public.pem`.
4. Jalankan **Enkripsi Semua File**.
5. Periksa status serta waktu per file dan total proses.
6. Unduh ZIP dan simpan file `.rsmedia` dari folder `hasil/`.

### 3. Dekripsi Banyak File

1. Buka halaman **Dekripsi File**.
2. Pilih file `.rsmedia` yang ingin dipulihkan.
3. Masukkan `private.pem` dan password yang sesuai.
4. Jalankan **Dekripsi Semua File**.
5. Periksa status serta waktu proses, lalu unduh ZIP hasil dekripsi.

**Catatan:** file `.rsmedia` tidak dapat langsung dibuka sebagai PDF, gambar, audio, atau video; lakukan dekripsi terlebih dahulu.

## Hasil Pengujian

Pengujian manual berikut berasal dari penggunaan aplikasi di lingkungan pengembangan lokal:

| ID | Skenario | Hasil |
|---|---|---|
| T01 | Enkripsi batch 3 file (PDF, JPEG, TXT) | **3 berhasil, 0 gagal**; total **0,141 detik** |
| T02 | Dekripsi batch 3 file | **3 berhasil, 0 gagal**; total **0,544 detik** |
| T03 | Perbandingan SHA-256 PDF asli dan PDF hasil dekripsi | **Identik** |

Hash SHA-256 hasil T03:

```text
DD5A70CBB1E68919F7D2AFCF661BA9F8ABCE96897CEB7BBF276D934667BB74A0
```

Waktu pengujian di atas merupakan **hasil satu sesi pengujian lokal**, bukan benchmark universal. Durasi dapat berbeda berdasarkan perangkat, ukuran file, serta kondisi sistem. Pengukuran proses server tidak mencakup seluruh waktu transfer atau interaksi pengguna.

### Pengujian Otomatis

Dari direktori utama proyek:

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q
```

Folder `tests/` memuat pengujian mesin kriptografi dan endpoint web. Jalankan ulang setelah perubahan kode dan periksa hasil aktual di terminal sebelum merilis versi baru.

## Struktur Repository

```text
RSA_Multimedia_Web_dan_GUI/
├── server.py              # Backend Flask dan endpoint operasi batch
├── desktop_launcher.py    # Pembuka GUI desktop menggunakan pywebview
├── rsa_core.py            # Enkripsi/dekripsi RSA-OAEP + AES-GCM
├── requirements.txt       # Dependensi backend
├── templates/
│   └── index.html         # Halaman utama dashboard
├── static/
│   ├── style.css          # Tampilan pink, sage, dan beige
│   └── app.js             # Interaksi UI dan proses batch
├── tests/
│   ├── test_crypto.py     # Pengujian fungsi kriptografi
│   └── test_web.py        # Pengujian endpoint web
├── README.md              # Dokumentasi proyek
└── .gitignore             # Pengecualian file rahasia dan lokal
```

`PANDUAN_SINGKAT.txt` dan `PANDUAN_TEMA.txt` merupakan dokumentasi tambahan yang tersedia di project.

## Keamanan dan Batasan

- **Jangan unggah** `private.pem`, password, `.env`, file pribadi, atau output terenkripsi ke GitHub.
- Private key dan password **dikirim ke backend Flask lokal** saat proses dekripsi. Jangan menjalankan server ini pada alamat publik tanpa autentikasi, HTTPS, pembatasan akses, dan audit keamanan.
- Server dijalankan di `127.0.0.1` untuk penggunaan satu komputer, **bukan deployment internet**.
- Nama asli file dapat tersimpan pada metadata header `.rsmedia`, sehingga **nama file tidak sepenuhnya dirahasiakan**.
- Riwayat antarmuka bersifat sementara, bukan log audit permanen.
- Keamanan kriptografi yang digunakan tidak otomatis berarti seluruh aplikasi aman; prototipe ini belum diaudit secara independen.

## Dokumentasi Tampilan

Project memiliki dua mode dengan **satu desain**. Screenshot asli dapat ditambahkan pada direktori `docs/screenshots/` setelah diverifikasi dan dibersihkan dari nama file atau informasi sensitif. Gunakan gambar dashboard web dan jendela desktop untuk menunjukkan konsistensi tampilannya.

## Referensi Teknis

- [NIST FIPS 197 — Advanced Encryption Standard (AES)](https://csrc.nist.gov/pubs/fips/197/final)
- [NIST SP 800-38D — Galois/Counter Mode (GCM)](https://csrc.nist.gov/pubs/sp/800/38/d/final)
- [RFC 8017 — PKCS #1: RSA Cryptography Specifications](https://www.rfc-editor.org/rfc/rfc8017)
- [Python cryptography documentation](https://cryptography.io/en/latest/)
- [Flask documentation](https://flask.palletsprojects.com/)
- [pywebview documentation](https://pywebview.flowrl.com/)

---

<div align="center">

**CipherDesk — RSA Multimedia Security**  
*Project pengembangan aplikasi kriptografi multimedia berbasis Python, Web, dan Desktop.*

</div>
