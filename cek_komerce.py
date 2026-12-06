"""Tes integrasi Komerce Shipping Cost API.
Jalankan: python cek_komerce.py [kode_pos_tujuan]
API key tidak pernah ditampilkan. Shipping Cost API memakai endpoint live.
"""
import json
import sys
import app as a

tujuan = sys.argv[1] if len(sys.argv) > 1 else '60136'
print('Mode ongkir       :', a.ONGKIR_MODE)
print('Base URL          :', a.KOMERCE_BASE_URL)
print('Panjang key       :', len(a.KOMERCE_API_KEY), '(0 = belum terbaca)')
print('Kode pos asal     :', a.BITESHIP_ORIGIN_POSTAL_CODE)
print('Kode pos tujuan   :', tujuan)
print('Kurir             :', a.KOMERCE_COURIERS)

if a.ONGKIR_MODE != 'komerce':
    raise SystemExit('Atur ONGKIR_MODE=komerce di file .env terlebih dahulu.')
if not a.KOMERCE_API_KEY:
    raise SystemExit('KOMERCE_API_KEY belum terbaca dari .env.')

try:
    asal_id = a.komerce_id_kode_pos(a.BITESHIP_ORIGIN_POSTAL_CODE)
    tujuan_id = a.komerce_id_kode_pos(tujuan)
    print('ID lokasi asal    :', asal_id)
    print('ID lokasi tujuan  :', tujuan_id)
    tarif = a.ambil_ongkir_komerce(tujuan, 600, 40000)
    print('\nTarif yang diterima aplikasi:')
    for item in tarif:
        print(' -', item['nama'], '| Rp' + format(item['harga'], ','), '|', item['estimasi'] or 'estimasi tidak tersedia')
except ValueError as error:
    print('\nGAGAL:', error)
    raise SystemExit(1)
