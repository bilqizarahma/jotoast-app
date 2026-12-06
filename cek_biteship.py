# """Tes cepat API key Biteship. Jalankan: python cek_biteship.py
# Skrip ini TIDAK menampilkan key kamu, hanya panjang dan awalannya."""
# import os
# import requests
# from dotenv import load_dotenv, find_dotenv

# jalur = find_dotenv(usecwd=True)
# print('File .env yang dibaca :', jalur or '(TIDAK DITEMUKAN)')
# load_dotenv(jalur)

# key = os.environ.get('BITESHIP_API_KEY', '')
# asal = os.environ.get('BITESHIP_ORIGIN_POSTAL_CODE', '').strip()
# print('Panjang key           :', len(key), '(key asli ratusan karakter)')
# print('Awalan key            :', key[:14])
# print('Ada spasi/kutip       :', key != key.strip() or key[:1] in '"\'' or key[-1:] in '"\'')
# print('Isi key hanya huruf x :', set(key.split('.')[-1]) == {'x'})
# print('Kode pos asal         :', asal)

# r = requests.post(
#     'https://api.biteship.com/v1/rates/couriers',
#     headers={'Authorization': key.strip()},
#     json={
#         'origin_postal_code': int(asal or 69162),
#         'destination_postal_code': 60136,
#         'couriers': 'jne',
#         'items': [{'name': 'tes', 'value': 20000, 'weight': 300, 'quantity': 1}],
#     },
#     timeout=15,
# )
# print('Balasan Biteship      : HTTP', r.status_code)
# print(r.text[:300])