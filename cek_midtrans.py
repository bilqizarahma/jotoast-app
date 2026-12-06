"""Tanya langsung ke Midtrans: kenapa status pesanan belum lunas?
Jalankan:  python cek_midtrans.py JT-D3C9E7
(ganti dengan kode pesananmu). Skrip ini TIDAK menampilkan key."""
import sys
import requests
import app as a

kode = (sys.argv[1] if len(sys.argv) > 1 else '').strip().upper()
if not kode:
    sys.exit('Pakai: python cek_midtrans.py KODE_PESANAN')

with a.app.app_context():
    t = a.Transaksi.query.filter_by(kode_pesanan=kode).first()
    if not t:
        sys.exit('Kode pesanan tidak ada di database ini.')

    print('Metode di database     :', t.metode_bayar)
    print('Status / pembayaran    :', t.status, '/', t.status_pembayaran)
    print('Total pesanan (app)    :', t.total_bayar)
    print('Order ID Midtrans      :', t.midtrans_order_id)
    print('Server key awalan      :', a.MIDTRANS_SERVER_KEY[:12], '| produksi:', a.MIDTRANS_PRODUCTION)

    if not t.midtrans_order_id:
        sys.exit('Pesanan ini belum punya Order ID Midtrans (belum pernah buka halaman bayar).')

    r = requests.get(
        f'{a.MIDTRANS_API_URL}/v2/{t.midtrans_order_id}/status',
        auth=(a.MIDTRANS_SERVER_KEY, ''),
        headers={'Accept': 'application/json'},
        timeout=15,
    )
    print('\nBalasan Midtrans HTTP  :', r.status_code)
    try:
        d = r.json()
        for k in ('status_code', 'transaction_status', 'fraud_status',
                  'payment_type', 'gross_amount', 'status_message'):
            print(f'  {k:20}:', d.get(k))
    except ValueError:
        print(r.text[:300])
