#!/usr/bin/env python3
"""Şifreli Harfingo yedeğini (.hfy) açar.

  python3 yedek_coz.py harfingo-kritik-20261215.tar.gz.hfy harfingo-yedek-ozel-anahtar.pem
  → harfingo-kritik-20261215.tar.gz

Gerekli: pip install cryptography. Özel anahtar yalnızca sende durur; sunucuya ya da depoya koyma.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from harfingo import yedek  # noqa: E402

if len(sys.argv) < 3:
    sys.exit(__doc__)
kaynak = Path(sys.argv[1]); ozel = Path(sys.argv[2]).read_bytes()
hedef = Path(sys.argv[3]) if len(sys.argv) > 3 else kaynak.with_suffix('') if kaynak.suffix == '.hfy' else kaynak.with_name(kaynak.name + '.acik')
ad = kaynak.name[:-4] if kaynak.name.endswith('.hfy') else kaynak.name
hedef.write_bytes(yedek.coz(kaynak.read_bytes(), ad, ozel))
print(f'açıldı: {hedef}')
