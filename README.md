# CipherDesk — RSA Multimedia Security (Web Edition)

Aplikasi web **lokal** untuk enkripsi/dekripsi file multimedia dari browser dengan backend Python. Tampilan menggunakan sidebar, dashboard, batch upload, tabel hasil, dan pengukuran durasi tiap file.

## Teknologi
- Python + Flask; HTML, CSS, dan JavaScript tanpa framework frontend tambahan.
- **RSA-OAEP SHA-256 3072-bit** untuk membungkus kunci AES acak.
- **AES-256-GCM** untuk kerahasiaan dan autentikasi isi file.
- Format `.rsmedia` **kompatibel** dengan aplikasi desktop terdahulu (`RSMEDIA1`).

## Instalasi dan menjalankan melalui VSCode (Windows)

1. Ekstrak folder `RSA_Multimedia_Web` dan pilih **File → Open Folder** di VSCode.
2. Pada terminal PowerShell di folder tersebut jalankan:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py
```

3. Kunjungi **http://127.0.0.1:5000** melalui Chrome/Edge.
4. Buka halaman **RSA Key**, masukkan password minimal 8 karakter, klik **Generate RSA Key**. Ekstrak ZIP kunci ke lokasi yang aman.
5. Buka **Enkripsi File**, pilih 1–10 file, unggah `public.pem`, lalu klik **Enkripsi Semua File**. Browser mengunduh ZIP yang berisi folder `hasil/` dan `ringkasan.json` (durasi per file dan total).
6. Buka **Dekripsi File**, pilih file `.rsmedia`, unggah `private.pem`, dan masukkan password. File hasil akan diunduh sebagai ZIP.

Batas default: maksimal **10 file per batch dan 10 MiB per file** (10 MiB = 10.485.760 byte). Format: PDF, DOC, DOCX, PNG, JPG, JPEG, BMP, GIF, WEBP, MP3, WAV, FLAC, M4A, OGG, MP4, MOV, MKV, AVI, WEBM, TXT, CSV, JSON.

## Perbedaan dengan versi Tkinter
- UI sekarang di browser, tidak lagi memerlukan jendela Tkinter.
- File diunggah ke **server Flask lokal pada komputer sendiri**, lalu diproses secara sementara dan output diunduh sebagai ZIP.
- Private key dan password **dikirim ke proses Flask lokal** saat dekripsi. Jangan buka port ke internet.
- Riwayat hanya pada memori halaman browser dan tidak persisten.
- Waktu yang ditampilkan merupakan waktu pemrosesan server; **belum mencakup seluruh durasi unggah/unduh jaringan**.

## Batasan keamanan
- Aplikasi hanya mendengarkan `127.0.0.1`; **tidak untuk deployment publik** tanpa autentikasi, HTTPS, pembatasan akses, audit, dan hardening server.
- Nama berkas asli tersimpan sebagai metadata header `.rsmedia`, sehingga **tidak disembunyikan oleh enkripsi**.
- Hanya mendukung satu pasangan kunci sesuai setiap proses. Hindari mengunggah private key, password, dan contoh file sensitif ke GitHub.
- File sementara dihapus sesudah request berakhir. Hasil akhir tersimpan di folder unduhan browser; lindungi folder tersebut.
- Antarmuka ini adalah prototipe pendidikan; belum diaudit secara independen.

## Struktur
```
RSA_Multimedia_Web/
├── server.py             # Flask API, validasi input, batch ZIP
├── rsa_core.py           # Mesin RSA/AES yang kompatibel dengan versi lama
├── templates/index.html  # Antarmuka dashboard
├── static/style.css      # Desain responsif
├── static/app.js         # Upload file, progres UI, riwayat sesi
├── tests/                # Pengujian backend
├── requirements.txt
└── .gitignore
```

## Menjalankan pengujian

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest -q
```

## Perbarui GitHub (setelah diuji)
Pindahkan konten folder ini ke repository lama lu **tanpa menimpa `.git`**. Jangan upload `.venv`, file `.pem`, dan file `.rsmedia`.

```powershell
git status
git add server.py rsa_core.py templates static tests requirements.txt README.md .gitignore
git commit -m "feat: add local web dashboard and batch multimedia processing"
git push origin main
```

`app.py` Tkinter lama boleh dipertahankan agar pengguna punya pilihan GUI desktop atau web. Pastikan README menjelaskan dua cara menjalankan jika keduanya dipertahankan.
