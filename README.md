# Order Management System

Website pemesanan sederhana menggunakan Python Flask, HTML, CSS, dan SQLite.

## 1. Persiapan di VS Code

Pastikan Python sudah terpasang. Buka folder proyek ini di VS Code, lalu buka Terminal.

Buat virtual environment:

```bash
python -m venv venv
```

Aktifkan virtual environment:

**Windows**
```bash
venv\Scripts\activate
```

**macOS / Linux**
```bash
source venv/bin/activate
```

Install library:

```bash
pip install -r requirements.txt
```

## 2. Menjalankan website

```bash
python app.py
```

Buka browser dan kunjungi:

`http://127.0.0.1:5000`

Database `database.db` dibuat otomatis ketika aplikasi pertama kali dijalankan.

## 3. Login admin

Buka:

`http://127.0.0.1:5000/admin/login`

Akun awal:
- Username: `admin`
- Password: `admin123`

**Segera ubah password default sebelum website dipakai sungguhan.** Untuk versi awal ini, password admin bisa diganti dengan mengubah akun di database atau menambahkan fitur ganti password.

## 4. Isi informasi website

Dari halaman admin:
- **Pengaturan perusahaan:** isi nama perusahaan dan informasi perusahaan, unggah banner.
- **Pengaturan QRIS:** unggah gambar QRIS yang akan ditampilkan kepada pelanggan.
- **Kelola menu:** tambahkan nama menu, deskripsi, harga, dan foto.
- **Pesanan masuk:** verifikasi pembayaran, ubah status menjadi diproses atau selesai.

Semua informasi perusahaan, banner, QRIS, serta menu sengaja tidak diisi dari awal agar kamu bisa memasukkan datamu sendiri.

## 5. Alur pelanggan

1. Pelanggan membuka halaman beranda.
2. Pelanggan memilih menu.
3. Pelanggan memilih Pick Up di Outlet, Dine In, atau Delivery.
4. Pelanggan mengisi data sesuai metode.
5. Total dihitung otomatis.
6. Pesanan dibuat dan halaman QRIS ditampilkan.
7. Pelanggan menyelesaikan pembayaran dalam waktu 5 menit lalu menekan tombol konfirmasi.
8. Admin memeriksa pembayaran dan mengubah status pesanan.

## Catatan penting

- QRIS pada versi ini adalah gambar QRIS yang kamu unggah. Aplikasi belum terhubung otomatis dengan bank atau penyedia pembayaran.
- Tombol konfirmasi pelanggan hanya mengirim status **Menunggu verifikasi**. Admin tetap harus memeriksa pembayaran.
- Penghitung waktu 5 menit ditampilkan pada halaman pembayaran. Untuk versi awal, aplikasi belum otomatis membatalkan pesanan saat waktu habis.
- Aplikasi ini ditujukan untuk pengembangan dan uji coba lokal. Sebelum dipublikasikan ke internet, perlu penguatan keamanan, HTTPS, pengelolaan akun admin, dan konfigurasi server produksi.
