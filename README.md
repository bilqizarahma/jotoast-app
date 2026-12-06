# Jotoast

Aplikasi e-commerce UMKM untuk Jotoast (ricebowl, tost, dan kopi). Pelanggan memesan lewat web, membayar, lalu mengambil atau menerima pesanan. Kasir dan owner mengelola pesanan, produk, serta laporan.

## Fitur

- Katalog menu, varian, keranjang, dan checkout pelanggan
- Pembayaran: tunai, QRIS (bukti bayar diverifikasi kasir), dan **pembayaran online Midtrans Snap (sandbox)**
- Pengiriman: ambil di outlet atau **diantar dengan ongkir dari Biteship (mode testing)**
- Kasir: daftar pesanan online, ubah status, konfirmasi pembayaran, transaksi langsung
- Owner: kelola produk dan kategori, laporan pendapatan dan penjualan, **analisis stok**
- Komponen komputasional (halaman Analisis Stok): Moving Average 3 minggu, peringatan restock (stok < 5), dan 5 produk terlaris

## Cara Menjalankan

1. Pasang dependensi: `pip install -r requirements.txt`
2. Salin `.env.example` menjadi `.env`, lalu isi kunci API (lihat bagian berikut). File `.env` tidak boleh di-commit.
3. Isi data awal bila database kosong: `python tambah_user.py`, lalu `python tambah_produk.py`
4. Jalankan: `python app.py`, lalu buka http://localhost:5000

Tanpa kunci API, aplikasi tetap berjalan seperti biasa. Opsi "Antar ke Alamat" dan "Pembayaran Online (Midtrans)" baru muncul di halaman checkout setelah kuncinya diisi.

## Kunci API (sandbox)

| Layanan | Variabel di `.env` | Dapatkan dari |
| --- | --- | --- |
| Midtrans | `MIDTRANS_SERVER_KEY`, `MIDTRANS_CLIENT_KEY` | dashboard.sandbox.midtrans.com, menu Settings > Access Keys |
| Biteship | `BITESHIP_API_KEY`, `BITESHIP_ORIGIN_POSTAL_CODE` | dashboard.biteship.com, menu Integrations (aktifkan Testing Mode) |

Notifikasi otomatis Midtrans (opsional): isi *Payment Notification URL* di dashboard Midtrans dengan `https://<alamat-publik>/midtrans/notifikasi`. Saat dijalankan di localhost, status pembayaran tetap diperbarui otomatis lewat pengecekan ke API Midtrans setiap halaman status dibuka.

Kartu uji Midtrans sandbox: `4811 1111 1111 1114`, CVV `123`, OTP `112233`.

## Menjalankan Tes

`python -m unittest discover -s tests`

## Anggota dan Peran

| Nama | Peran |
| --- | --- |
| (isi) | Product Owner |
| (isi) | Scrum Master |
| (isi) | UI/UX Designer |
| (isi) | Backend Developer |
| (isi) | Frontend Developer |
| (isi) | QA / Tester |
| (isi) | Dokumentasi & Branding |
