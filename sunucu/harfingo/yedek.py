"""Yedek şifreleme (karma: RSA-4096 OAEP + AES-256-GCM).

Sunucuda yalnızca AÇIK anahtar vardır (sunucu/yedek-acik-anahtar.pem, depoda): sunucu yedeği şifreleyebilir ama
açamaz. ÖZEL anahtar yalnızca sahibindedir; sunucu ya da Telegram ele geçirilse bile yedekler okunamaz.

Dosya biçimi (.hfy):  b'HFY1' | 2 bayt anahtar uzunluğu | RSA-OAEP(SHA-256) ile şifreli 32 baytlık AES anahtarı |
                      12 bayt nonce | AES-256-GCM şifreli metin (+16 bayt etiket; dosya adı ek doğrulama verisi)
Açmak: python3 sunucu/tools/yedek_coz.py YEDEK.hfy OZEL_ANAHTAR.pem  [ÇIKTI]
"""
import os
import struct
from pathlib import Path

from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

SIHIR = b'HFY1'
ACIK_ANAHTAR = Path(__file__).resolve().parent.parent / 'yedek-acik-anahtar.pem'
_OAEP = padding.OAEP(mgf=padding.MGF1(algorithm=hashes.SHA256()), algorithm=hashes.SHA256(), label=None)


def sifrele(veri: bytes, ad: str, acik_anahtar_yolu=None) -> bytes:
    acik = serialization.load_pem_public_key(Path(acik_anahtar_yolu or ACIK_ANAHTAR).read_bytes())
    anahtar = AESGCM.generate_key(bit_length=256); nonce = os.urandom(12)
    sarili = acik.encrypt(anahtar, _OAEP)
    return SIHIR + struct.pack('>H', len(sarili)) + sarili + nonce + AESGCM(anahtar).encrypt(nonce, veri, ad.encode())


def coz(paket: bytes, ad: str, ozel_anahtar_pem: bytes, parola=None) -> bytes:
    if paket[:4] != SIHIR:
        raise ValueError('Harfingo yedeği değil (HFY1 başlığı yok)')
    n = struct.unpack('>H', paket[4:6])[0]
    ozel = serialization.load_pem_private_key(ozel_anahtar_pem, password=parola)
    anahtar = ozel.decrypt(paket[6:6 + n], _OAEP)
    nonce = paket[6 + n:18 + n]
    return AESGCM(anahtar).decrypt(nonce, paket[18 + n:], ad.encode())


def dosya_sifrele(kaynak, hedef=None, acik_anahtar_yolu=None):
    kaynak = Path(kaynak); hedef = Path(hedef or f'{kaynak}.hfy')
    hedef.write_bytes(sifrele(kaynak.read_bytes(), kaynak.name, acik_anahtar_yolu))
    os.chmod(hedef, 0o600)
    return hedef
