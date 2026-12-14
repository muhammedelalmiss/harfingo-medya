"""İller ligi: haftalık lig puanlarının oyuncuların memleketine (plaka) göre toplamı.

Haftalık lig belgelerinde (weeks/{pazartesi}/scores/{uid}) plaka yok; memleket önce sunucunun oyuncu kaydından
(/var/lib/harfingo/oyuncu_durum.db, oyunun nabzındaki 'il' = memleket), yoksa tüm zamanlar sıralamasından
(players/{uid}.plate) alınır. Memleketini seçmemiş (0) oyuncular sayılmaz.
Sıralama ildeki TOPLAM puana göre: "arkadaşını getir, ilini zirveye taşı".
"""
import json
import sqlite3
from pathlib import Path

ILLER = json.load(open(Path(__file__).with_name('iller.json'), encoding='utf-8'))
DURUM_DB = Path('/var/lib/harfingo/oyuncu_durum.db')


def yerel_memleketler(yol=DURUM_DB):
    try:
        c = sqlite3.connect(f'file:{yol}?mode=ro', uri=True, timeout=10)
        try:
            return {u: p for u, p in c.execute('SELECT uid, il FROM durum WHERE il > 0')}
        finally:
            c.close()
    except sqlite3.Error:
        return {}


def sirala(puanlar, memleket):
    """puanlar: [{'id': uid, 'score': n}], memleket: {uid: plaka} → [{'plaka', 'il', 'puan', 'oyuncu'}] (puana göre)."""
    iller = {}
    for p in puanlar:
        plaka = memleket.get(p.get('id'))
        puan = int(p.get('score') or 0)
        if not plaka or puan <= 0 or str(plaka) not in ILLER:
            continue
        x = iller.setdefault(int(plaka), {'plaka': int(plaka), 'il': ILLER[str(plaka)], 'puan': 0, 'oyuncu': 0})
        x['puan'] += puan; x['oyuncu'] += 1
    return sorted(iller.values(), key=lambda x: (-x['puan'], -x['oyuncu'], x['plaka']))


def hesapla(firebase, hafta):
    """Firestore'dan haftanın puanlarını okuyup il sıralamasını döndürür."""
    puanlar = firebase.hepsi(f'weeks/{hafta}/scores')
    memleket = yerel_memleketler()
    eksik = [p['id'] for p in puanlar if p.get('id') not in memleket]
    if eksik:   # sunucuya hiç nabız göndermemiş oyuncular: tüm zamanlar kaydındaki plaka
        for b in firebase.hepsi('players'):
            if b.get('id') in eksik and b.get('plate'):
                memleket[b['id']] = int(b['plate'])
    return sirala(puanlar, memleket)
