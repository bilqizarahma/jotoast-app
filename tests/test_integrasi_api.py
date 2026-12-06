import hashlib
import os
import unittest
from unittest.mock import MagicMock, patch

os.environ['JOTOAST_DB'] = 'sqlite:///:memory:'

import app as aplikasi  # noqa: E402
from app import (  # noqa: E402
    DetailTransaksi,
    Kategori,
    Produk,
    Transaksi,
    app,
    db,
    hitung_laporan_keuangan,
    ambil_data_transaksi_lunas,
)

KUNCI_SERVER = 'SB-Mid-server-uji'


def respons(data, status=200):
    palsu = MagicMock()
    palsu.status_code = status
    palsu.json.return_value = data
    return palsu


def respons_biteship():
    return respons({
        'success': True,
        'pricing': [
            {
                'courier_code': 'jne', 'courier_name': 'JNE',
                'courier_service_code': 'reg', 'courier_service_name': 'Reguler',
                'duration': '2 - 3 days', 'price': 18000,
            },
            {
                'courier_code': 'sicepat', 'courier_name': 'SiCepat',
                'courier_service_code': 'reg', 'courier_service_name': 'Reguler',
                'duration': '1 - 2 days', 'price': 12000,
            },
        ],
    })


def tanda_tangan(order_id, status_code, gross_amount, kunci=KUNCI_SERVER):
    bahan = f'{order_id}{status_code}{gross_amount}{kunci}'
    return hashlib.sha512(bahan.encode()).hexdigest()


class IntegrasiApiTests(unittest.TestCase):
    def setUp(self):
        app.config.update(TESTING=True)
        self.pengaturan = [
            patch.object(aplikasi, 'BITESHIP_API_KEY', 'biteship_test.uji'),
            patch.object(aplikasi, 'BITESHIP_ORIGIN_POSTAL_CODE', '60111'),
            patch.object(aplikasi, 'MIDTRANS_SERVER_KEY', KUNCI_SERVER),
            patch.object(aplikasi, 'MIDTRANS_CLIENT_KEY', 'SB-Mid-client-uji'),
            patch.object(aplikasi, 'MIDTRANS_SIGNATURE_KEY', KUNCI_SERVER),
        ]
        for pengaturan in self.pengaturan:
            pengaturan.start()
            self.addCleanup(pengaturan.stop)

        with app.app_context():
            db.drop_all()
            db.create_all()
            kategori = Kategori(nama='Tost')
            db.session.add(kategori)
            db.session.flush()
            produk = Produk(
                nama='Tost Coklat Keju', harga=20000, harga_modal=12000,
                kategori_id=kategori.id, stok=10, status_ready=True,
            )
            db.session.add(produk)
            db.session.commit()
            self.produk_id = produk.id

        self.client = app.test_client()
        with self.client.session_transaction() as sesi:
            sesi['cart'] = {f'{self.produk_id}-0': 2}

    def form_antar(self, **tambahan):
        data = {
            'nama_pemesan': 'Budi',
            'metode_bayar': 'QRIS',
            'jenis_pesanan': 'Antar',
            'alamat_kirim': 'Jl. Mawar No. 1',
            'kode_pos': '60234',
            'kurir': 'jne|reg',
        }
        data.update(tambahan)
        return data

    def buat_pesanan_midtrans(self, ongkir=0):
        with app.app_context():
            transaksi = Transaksi(
                nama_pemesan='Siti', metode_bayar='Midtrans',
                tipe_pembayaran='Non Tunai', total_harga=40000, ongkir=ongkir,
                sumber='Online', status='Menunggu Pembayaran',
                kode_pesanan='JT-ABC123',
            )
            db.session.add(transaksi)
            db.session.flush()
            db.session.add(DetailTransaksi(
                transaksi_id=transaksi.id, produk_id=self.produk_id,
                nama_produk='Tost Coklat Keju', harga=20000, harga_modal=12000,
                jumlah=2, subtotal=40000,
            ))
            db.session.commit()
            return transaksi.id

    # ---------- Biteship ----------

    def test_cek_ongkir_urut_termurah_dan_berat_dihitung(self):
        with patch.object(aplikasi.requests, 'post', return_value=respons_biteship()) as post:
            hasil = self.client.get('/checkout/ongkir?kode_pos=60234')

        self.assertEqual(hasil.status_code, 200)
        harga = [opsi['harga'] for opsi in hasil.get_json()['opsi']]
        self.assertEqual(harga, [12000, 18000])

        isi = post.call_args.kwargs['json']
        self.assertEqual(isi['origin_postal_code'], 60111)
        self.assertEqual(isi['destination_postal_code'], 60234)
        self.assertEqual(isi['items'][0]['weight'], 2 * aplikasi.BERAT_PER_PORSI_GRAM)
        self.assertEqual(isi['items'][0]['value'], 40000)

    def test_cek_ongkir_kode_pos_tidak_valid(self):
        hasil = self.client.get('/checkout/ongkir?kode_pos=12ab')
        self.assertEqual(hasil.status_code, 400)

    def test_cek_ongkir_api_gagal_memberi_pesan(self):
        gagal = respons({'success': False, 'error': 'x'}, status=400)
        with patch.object(aplikasi.requests, 'post', return_value=gagal):
            hasil = self.client.get('/checkout/ongkir?kode_pos=60234')
        self.assertEqual(hasil.status_code, 502)
        self.assertIn('error', hasil.get_json())

    def test_checkout_antar_menyimpan_ongkir_dari_server(self):
        with patch.object(aplikasi.requests, 'post', return_value=respons_biteship()):
            hasil = self.client.post('/checkout', data=self.form_antar())

        self.assertEqual(hasil.status_code, 302)
        with app.app_context():
            transaksi = Transaksi.query.one()
            self.assertEqual(transaksi.jenis_pesanan, 'Antar')
            self.assertEqual(transaksi.total_harga, 40000)
            self.assertEqual(transaksi.ongkir, 18000)
            self.assertEqual(transaksi.total_bayar, 58000)
            self.assertEqual(transaksi.kurir, 'JNE Reguler')
            self.assertEqual(db.session.get(Produk, self.produk_id).stok, 8)

    def test_checkout_antar_layanan_palsu_ditolak(self):
        with patch.object(aplikasi.requests, 'post', return_value=respons_biteship()):
            self.client.post('/checkout', data=self.form_antar(kurir='jne|gratis'))
        with app.app_context():
            self.assertEqual(Transaksi.query.count(), 0)

    def test_checkout_antar_tunai_ditolak(self):
        with patch.object(aplikasi.requests, 'post', return_value=respons_biteship()):
            self.client.post('/checkout', data=self.form_antar(metode_bayar='Tunai'))
        with app.app_context():
            self.assertEqual(Transaksi.query.count(), 0)

    def test_checkout_ambil_tetap_seperti_semula(self):
        self.client.post('/checkout', data={
            'nama_pemesan': 'Budi', 'metode_bayar': 'Tunai',
        })
        with app.app_context():
            transaksi = Transaksi.query.one()
            self.assertEqual(transaksi.jenis_pesanan, 'Ambil')
            self.assertEqual(transaksi.ongkir, 0)
            self.assertEqual(transaksi.status, 'Diproses')
            self.assertEqual(transaksi.total_bayar, 40000)

    # ---------- tampilan ----------

    def test_checkout_menampilkan_opsi_baru_hanya_jika_api_aktif(self):
        halaman = self.client.get('/checkout').get_data(as_text=True)
        self.assertIn('Antar ke Alamat', halaman)
        self.assertIn('Transfer (TF)', halaman)

        with patch.object(aplikasi, 'BITESHIP_API_KEY', ''), \
                patch.object(aplikasi, 'MIDTRANS_SERVER_KEY', ''):
            halaman = self.client.get('/checkout').get_data(as_text=True)
        self.assertNotIn('Antar ke Alamat', halaman)
        self.assertNotIn('Transfer (TF)', halaman)
        self.assertIn('Non-tunai (QRIS)', halaman)

    def test_pesanan_antar_memakai_istilah_siap_dikirim(self):
        with patch.object(aplikasi.requests, 'post', return_value=respons_biteship()):
            self.client.post('/checkout', data=self.form_antar())
        with app.app_context():
            transaksi = Transaksi.query.one()
            transaksi.status = 'Siap Diambil'
            transaksi.status_pembayaran = 'Lunas'
            db.session.commit()
            kode, id_transaksi = transaksi.kode_pesanan, transaksi.id

        halaman = self.client.get(f'/pesanan/{kode}').get_data(as_text=True)
        self.assertIn('Siap Dikirim', halaman)
        self.assertIn('Jl. Mawar No. 1', halaman)
        self.assertNotIn('Ambil di outlet atas nama', halaman)

        with self.client.session_transaction() as sesi:
            sesi['role'] = 'kasir'
        detail = self.client.get(f'/kasir/pesanan/{id_transaksi}').get_data(as_text=True)
        self.assertIn('Ongkos kirim', detail)
        self.assertIn('Rp58.000', detail)

    # ---------- Midtrans ----------

    def test_halaman_bayar_midtrans_membuat_token_dengan_nominal_benar(self):
        id_transaksi = self.buat_pesanan_midtrans(ongkir=12000)
        snap = respons({'token': 'token-snap-uji', 'redirect_url': 'x'}, status=201)

        with patch.object(aplikasi.requests, 'post', return_value=snap) as post:
            hasil = self.client.get('/pesanan/JT-ABC123/bayar-online')

        self.assertEqual(hasil.status_code, 200)
        self.assertIn('token-snap-uji', hasil.get_data(as_text=True))

        isi = post.call_args.kwargs['json']
        self.assertEqual(isi['transaction_details']['gross_amount'], 52000)
        total_item = sum(i['price'] * i['quantity'] for i in isi['item_details'])
        self.assertEqual(total_item, 52000)
        self.assertEqual(post.call_args.kwargs['auth'], (KUNCI_SERVER, ''))

        with app.app_context():
            transaksi = db.session.get(Transaksi, id_transaksi)
            self.assertEqual(transaksi.midtrans_token, 'token-snap-uji')
            self.assertTrue(transaksi.midtrans_order_id.startswith('JT-ABC123-'))

    def kirim_notifikasi(self, order_id, status, gross='40000.00', **tambahan):
        data = {
            'order_id': order_id, 'status_code': '200', 'gross_amount': gross,
            'transaction_status': status, 'fraud_status': 'accept',
            'signature_key': tanda_tangan(order_id, '200', gross),
        }
        data.update(tambahan)
        return self.client.post('/midtrans/notifikasi', json=data)

    def siapkan_order_midtrans(self, ongkir=0):
        id_transaksi = self.buat_pesanan_midtrans(ongkir=ongkir)
        with app.app_context():
            transaksi = db.session.get(Transaksi, id_transaksi)
            transaksi.midtrans_order_id = 'JT-ABC123-1A2B'
            transaksi.midtrans_token = 'token-lama'
            db.session.commit()
        return id_transaksi

    def test_notifikasi_settlement_melunasi_pesanan(self):
        id_transaksi = self.siapkan_order_midtrans()
        hasil = self.kirim_notifikasi('JT-ABC123-1A2B', 'settlement')

        self.assertEqual(hasil.status_code, 200)
        with app.app_context():
            transaksi = db.session.get(Transaksi, id_transaksi)
            self.assertEqual(transaksi.status_pembayaran, 'Lunas')
            self.assertEqual(transaksi.status, 'Diproses')
            self.assertEqual(transaksi.uang_diterima, 40000)
            self.assertIsNotNone(transaksi.waktu_bayar)

    def test_notifikasi_tanda_tangan_salah_ditolak(self):
        id_transaksi = self.siapkan_order_midtrans()
        hasil = self.kirim_notifikasi(
            'JT-ABC123-1A2B', 'settlement', signature_key='palsu'
        )

        self.assertEqual(hasil.status_code, 403)
        with app.app_context():
            self.assertEqual(
                db.session.get(Transaksi, id_transaksi).status_pembayaran,
                'Belum Dibayar',
            )

    def test_notifikasi_nominal_tidak_cocok_diabaikan(self):
        id_transaksi = self.siapkan_order_midtrans()
        self.kirim_notifikasi('JT-ABC123-1A2B', 'settlement', gross='1000.00')
        with app.app_context():
            self.assertEqual(
                db.session.get(Transaksi, id_transaksi).status_pembayaran,
                'Belum Dibayar',
            )

    def test_notifikasi_kedaluwarsa_mengosongkan_token(self):
        id_transaksi = self.siapkan_order_midtrans()
        self.kirim_notifikasi('JT-ABC123-1A2B', 'expire')
        with app.app_context():
            transaksi = db.session.get(Transaksi, id_transaksi)
            self.assertIsNone(transaksi.midtrans_token)
            self.assertEqual(transaksi.status_pembayaran, 'Belum Dibayar')

    def test_sinkron_pembayaran_tanpa_webhook(self):
        id_transaksi = self.siapkan_order_midtrans(ongkir=12000)
        status = respons({
            'transaction_status': 'capture', 'fraud_status': 'accept',
            'gross_amount': '52000.00',
        })
        with patch.object(aplikasi.requests, 'get', return_value=status):
            hasil = self.client.post('/pesanan/JT-ABC123/sinkron-pembayaran')

        self.assertEqual(hasil.status_code, 200)
        self.assertEqual(hasil.get_json()['status_pembayaran'], 'Lunas')
        with app.app_context():
            self.assertEqual(db.session.get(Transaksi, id_transaksi).uang_diterima, 52000)

    # ---------- laporan tidak terpengaruh ongkir ----------

    def test_pendapatan_laporan_tidak_memasukkan_ongkir(self):
        id_transaksi = self.siapkan_order_midtrans(ongkir=12000)
        self.kirim_notifikasi('JT-ABC123-1A2B', 'settlement', gross='52000.00')

        with app.app_context():
            lunas, rincian = ambil_data_transaksi_lunas()
            laporan = hitung_laporan_keuangan(None, None, lunas, rincian)
            self.assertEqual(laporan['pendapatan'], 40000)
            self.assertEqual(laporan['laba_tercatat'], 16000)


if __name__ == '__main__':
    unittest.main()
