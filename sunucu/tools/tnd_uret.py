#!/usr/bin/env python3
"""Türkiye Ne Diyor? başlangıç soru bankası → sunucu/icerik/tnd.json

Her soru: en çok verilen 6 cevap ve yaklaşık yüzdeleri (başlangıç tahmini; oyuncu cevapları geldikçe
sunucu yüzdeleri gerçek cevaplarla günceller). 'esler': aynı sayılacak yazımlar (ekler ayrıca otomatik eşleşir).
Kullanım: python3 tnd_uret.py > ../icerik/tnd.json
"""
import json

S = [
    ("Kahvaltıda olmazsa olmaz?", [("PEYNİR", 30, "BEYAZ PEYNİR KAŞAR"), ("ZEYTİN", 22, ""), ("ÇAY", 18, ""), ("YUMURTA", 12, "OMLET HAŞLANMIŞ YUMURTA"), ("SİMİT", 10, "EKMEK"), ("BAL", 8, "KAYMAK BAL KAYMAK")]),
    ("Kışın aklına ilk gelen şey?", [("KAR", 34, "KARTOPU"), ("SOĞUK", 20, "AYAZ"), ("SOBA", 14, "KALORİFER"), ("MONT", 12, "KABAN ATKI BERE"), ("SALEP", 10, "SICAK ÇİKOLATA"), ("YILBAŞI", 10, "")]),
    ("Annelerin en sık söylediği söz?", [("ÜŞÜTECEKSİN", 26, "ÜŞÜTÜRSÜN HIRKA GİY"), ("YEMEK", 22, "YEMEĞİNİ YE SOFRAYA GEL"), ("TELEFON", 16, "BIRAK ŞU TELEFONU"), ("ODANI TOPLA", 14, "ODA DAĞINIK TOPLA"), ("DERS", 12, "DERSİNİ ÇALIŞ"), ("GEÇ KALDIN", 10, "NEREDESİN SAAT KAÇ")]),
    ("Bayramda en çok ne yapılır?", [("EL ÖPMEK", 32, "EL ÖPME"), ("ŞEKER", 22, "TATLI ÇİKOLATA"), ("ZİYARET", 18, "AKRABA MİSAFİR"), ("HARÇLIK", 14, "PARA"), ("BAKLAVA", 8, ""), ("TATİL", 6, "")]),
    ("Pazara gidince ilk ne alınır?", [("DOMATES", 30, ""), ("PATATES", 18, ""), ("SOĞAN", 14, ""), ("MEYVE", 14, "ELMA PORTAKAL MANDALİNA"), ("BİBER", 12, ""), ("SALATALIK", 12, "HIYAR")]),
    ("Yaz tatilinde nereye gidilir?", [("ANTALYA", 30, ""), ("BODRUM", 20, ""), ("KÖY", 16, "MEMLEKET"), ("İZMİR", 12, "ÇEŞME"), ("DENİZ", 12, "SAHİL PLAJ"), ("FETHİYE", 10, "MARMARİS")]),
    ("Türk mutfağının en meşhur yemeği?", [("KEBAP", 34, "ADANA KEBAP İSKENDER DÖNER"), ("BAKLAVA", 18, ""), ("MANTI", 14, ""), ("LAHMACUN", 12, "PİDE"), ("DOLMA", 12, "SARMA"), ("KÖFTE", 10, "")]),
    ("Çocukken en çok oynanan oyun?", [("SAKLAMBAÇ", 30, ""), ("YAKAN TOP", 20, "YAKAN"), ("İP ATLAMA", 14, "İP"), ("SEK SEK", 12, "SEKSEK"), ("BEŞ TAŞ", 12, "BEŞTAŞ"), ("MİSKET", 12, "BİLYE")]),
    ("Çantada mutlaka olan şey?", [("TELEFON", 26, ""), ("CÜZDAN", 22, "PARA"), ("ANAHTAR", 18, ""), ("MENDİL", 14, "PEÇETE ISLAK MENDİL"), ("ŞARJ", 10, "POWERBANK ŞARJ ALETİ"), ("SU", 10, "")]),
    ("İstanbul denince akla gelen?", [("BOĞAZ", 28, "BOĞAZİÇİ KÖPRÜ"), ("TRAFİK", 22, ""), ("GALATA", 14, "GALATA KULESİ"), ("AYASOFYA", 14, ""), ("VAPUR", 12, "MARTI"), ("SİMİT", 10, "")]),
    ("Misafire ilk ne ikram edilir?", [("ÇAY", 34, ""), ("KAHVE", 26, "TÜRK KAHVESİ"), ("KOLONYA", 14, ""), ("LOKUM", 10, "ŞEKER"), ("KURABİYE", 8, "KEK PASTA"), ("MEYVE", 8, "")]),
    ("Sınav sabahı ne yapılır?", [("DUA", 26, "DUA ETMEK"), ("KAHVALTI", 22, ""), ("TEKRAR", 18, "TEKRAR ETMEK ÇALIŞMAK"), ("KALEM", 12, "KALEM SİLGİ"), ("HEYECAN", 12, "STRES"), ("ERKEN KALKMAK", 10, "ERKEN UYANMAK")]),
    ("Evde en çok kaybolan eşya?", [("KUMANDA", 36, ""), ("ANAHTAR", 22, ""), ("ŞARJ", 14, "ŞARJ ALETİ"), ("ÇORAP", 12, "ÇORAP TEKİ"), ("TOKA", 8, "TARAK"), ("GÖZLÜK", 8, "")]),
    ("Doğum gününde olmazsa olmaz?", [("PASTA", 40, "DOĞUM GÜNÜ PASTASI"), ("HEDİYE", 22, ""), ("MUM", 14, ""), ("BALON", 10, ""), ("ŞARKI", 8, "İYİ Kİ DOĞDUN"), ("PARTİ", 6, "")]),
    ("Deniz kenarında ne yenir?", [("BALIK", 40, "BALIK EKMEK HAMSİ LEVREK"), ("MISIR", 18, ""), ("DONDURMA", 16, ""), ("KARPUZ", 10, ""), ("MİDYE", 10, "MİDYE DOLMA"), ("GÖZLEME", 6, "")]),
    ("Sabah uyanınca ilk ne yapılır?", [("TELEFON", 30, "TELEFONA BAKMAK"), ("YÜZ YIKAMAK", 22, "YÜZÜMÜ YIKARIM YÜZ"), ("ÇAY", 14, "KAHVE"), ("TUVALET", 14, "LAVABO"), ("ESNEMEK", 10, "GERİNMEK"), ("ALARM", 10, "ALARMI KAPATMAK ERTELEMEK")]),
    ("Karadeniz denince akla gelen?", [("HAMSİ", 34, ""), ("YAYLA", 18, ""), ("ÇAY", 16, ""), ("YAĞMUR", 12, ""), ("HORON", 12, "KEMENÇE"), ("UZUNGÖL", 8, "TRABZON RİZE")]),
    ("Okulda en sevilen ders?", [("BEDEN", 36, "BEDEN EĞİTİMİ SPOR"), ("MATEMATİK", 18, ""), ("RESİM", 16, ""), ("MÜZİK", 12, ""), ("TÜRKÇE", 10, "EDEBİYAT"), ("TARİH", 8, "")]),
    ("Yağmur yağınca ne yapılır?", [("ŞEMSİYE", 40, ""), ("EVDE OTURMAK", 18, "EVDE KALMAK"), ("ÇAY", 14, "ÇAY İÇMEK"), ("KOŞMAK", 10, "SIĞINMAK SAKLANMAK"), ("CAMDAN BAKMAK", 10, "PENCERE"), ("UYUMAK", 8, "")]),
    ("Bir Türk düğününde olmazsa olmaz?", [("HALAY", 34, "GÖBEK OYUN"), ("TAKI", 26, "ALTIN TAKMAK"), ("PASTA", 10, ""), ("DAVUL", 10, "ZURNA"), ("GELİNLİK", 10, "GELİN"), ("YEMEK", 10, "PİLAV")]),
    ("Arabada uzun yolda ne yapılır?", [("MÜZİK", 32, "ŞARKI"), ("UYUMAK", 20, ""), ("ÇEKİRDEK", 16, "YEMEK ATIŞTIRMAK"), ("MOLA", 14, "DİNLENME TESİSİ"), ("SOHBET", 10, "KONUŞMAK"), ("MANZARA", 8, "CAMDAN BAKMAK")]),
    ("Ramazan denince akla gelen?", [("İFTAR", 30, ""), ("SAHUR", 22, "DAVULCU"), ("PİDE", 18, "RAMAZAN PİDESİ"), ("ORUÇ", 16, ""), ("GÜLLAÇ", 8, ""), ("TERAVİH", 6, "")]),
    ("Telefonda en çok kullanılan uygulama?", [("WHATSAPP", 36, "WP WATSAP"), ("INSTAGRAM", 26, "İNSTAGRAM"), ("YOUTUBE", 14, ""), ("TIKTOK", 12, "TİKTOK"), ("GOOGLE", 6, "HARİTA"), ("OYUN", 6, "HARFİNGO")]),
    ("Hasta olunca ne içilir?", [("ÇORBA", 30, "TAVUK SUYU"), ("ADAÇAYI", 18, "IHLAMUR BİTKİ ÇAYI"), ("İLAÇ", 16, ""), ("LİMON", 14, "LİMONLU SU"), ("BAL", 12, "ZENCEFİL"), ("PORTAKAL SUYU", 10, "PORTAKAL")]),
    ("Kahvenin yanında ne olur?", [("SU", 36, ""), ("LOKUM", 30, ""), ("ÇİKOLATA", 14, ""), ("SOHBET", 10, ""), ("FAL", 6, "KAHVE FALI"), ("KURABİYE", 4, "")]),
    ("Türkiye'nin en güzel şehri?", [("İSTANBUL", 32, ""), ("İZMİR", 18, ""), ("ANTALYA", 14, ""), ("TRABZON", 12, ""), ("MARDİN", 12, ""), ("ESKİŞEHİR", 12, "BURSA")]),
    ("Pikniğe ne götürülür?", [("MANGAL", 34, "ET KÖFTE"), ("SEMAVER", 18, "ÇAY"), ("KARPUZ", 14, "MEYVE"), ("TOP", 12, ""), ("ÖRTÜ", 12, "BATTANİYE"), ("SALATA", 10, "")]),
    ("Sinemada ne yenir?", [("MISIR", 54, "PATLAMIŞ MISIR"), ("KOLA", 20, "GAZOZ İÇECEK"), ("CİPS", 10, ""), ("NACHOS", 6, ""), ("ŞEKER", 6, "ÇİKOLATA"), ("ÇEKİRDEK", 4, "")]),
    ("Bir futbol maçında ne duyulur?", [("GOL", 34, ""), ("DÜDÜK", 18, "HAKEM"), ("TEZAHÜRAT", 16, "MARŞ"), ("OFSAYT", 12, ""), ("PENALTI", 10, ""), ("KORNER", 10, "FAUL")]),
    ("Okula giderken çantaya ne konur?", [("KİTAP", 30, "DEFTER"), ("KALEM", 24, "KALEMLİK"), ("BESLENME", 16, "YEMEK SANDVİÇ"), ("SU", 12, "MATARA"), ("SİLGİ", 10, ""), ("CETVEL", 8, "")]),
    ("Çay ile ne yenir?", [("SİMİT", 30, ""), ("POĞAÇA", 22, ""), ("KURABİYE", 16, "BİSKÜVİ"), ("BÖREK", 14, ""), ("KEK", 10, "PASTA"), ("ŞEKER", 8, "")]),
    ("Kötü günde aranan kişi?", [("ANNE", 40, "ANNEM"), ("EN YAKIN ARKADAŞ", 24, "ARKADAŞ KANKA"), ("BABA", 12, "BABAM"), ("KARDEŞ", 12, ""), ("SEVGİLİ", 8, "EŞ"), ("KİMSE", 4, "")]),
    ("Yeni yılda ne dilenir?", [("SAĞLIK", 40, ""), ("MUTLULUK", 22, "HUZUR"), ("PARA", 16, "ZENGİNLİK"), ("AŞK", 10, "SEVGİLİ"), ("İŞ", 6, "BAŞARI"), ("BARIŞ", 6, "")]),
    ("Kahvede (kahvehanede) ne oynanır?", [("OKEY", 40, ""), ("TAVLA", 30, ""), ("İSKAMBİL", 12, "KAĞIT PİŞTİ BATAK"), ("DAMA", 8, ""), ("SATRANÇ", 6, ""), ("101", 4, "YÜZBİR")]),
    ("Bir Türk evinde salonda ne bulunur?", [("KANEPE", 28, "KOLTUK"), ("TELEVİZYON", 26, "TV"), ("HALI", 16, ""), ("VİTRİN", 12, "BÜFE"), ("SEHPA", 10, ""), ("DANTEL", 8, "")]),
    ("Sokak lezzeti denince akla gelen?", [("SİMİT", 26, ""), ("KOKOREÇ", 22, ""), ("MİDYE", 18, "MİDYE DOLMA"), ("DÖNER", 14, "DÜRÜM"), ("KUMPİR", 10, ""), ("KESTANE", 10, "MISIR")]),
    ("Spor salonunda en çok yapılan?", [("KOŞU", 30, "KOŞU BANDI"), ("AĞIRLIK", 26, "AĞIRLIK KALDIRMAK"), ("BİSİKLET", 14, ""), ("ŞINAV", 12, "MEKİK"), ("ESNEME", 10, "ISINMA"), ("SELFİE", 8, "FOTOĞRAF")]),
    ("Hafta sonu ne yapılır?", [("UYUMAK", 30, "GEÇ KALKMAK"), ("GEZMEK", 22, "DIŞARI ÇIKMAK"), ("KAHVALTI", 18, "SERPME KAHVALTI"), ("TEMİZLİK", 12, ""), ("FİLM", 10, "DİZİ"), ("AİLE", 8, "AİLE ZİYARETİ")]),
    ("Köyde ne olur?", [("TAVUK", 24, "HOROZ"), ("İNEK", 22, ""), ("TARLA", 18, "BAHÇE"), ("TEMİZ HAVA", 14, "HAVA"), ("TANDIR", 12, "KÖY EKMEĞİ"), ("ÇEŞME", 10, "")]),
    ("En sevilen meyve?", [("ÇİLEK", 26, ""), ("KARPUZ", 22, ""), ("MUZ", 16, ""), ("ELMA", 14, ""), ("KİRAZ", 12, ""), ("ÜZÜM", 10, "")]),
    ("Ev taşırken en zor taşınan şey?", [("BUZDOLABI", 30, "DOLAP"), ("KOLTUK", 22, "KANEPE"), ("ÇAMAŞIR MAKİNESİ", 18, "MAKİNE"), ("PİYANO", 10, ""), ("YATAK", 10, "BAZA"), ("KİTAPLAR", 10, "KİTAP")]),
    ("Bir Türk dizisinde mutlaka olan?", [("AŞK", 30, "AŞK ÜÇGENİ"), ("ENTRİKA", 20, "İHANET"), ("AĞLAMA", 16, "DRAM"), ("KAYNANA", 14, ""), ("TOKAT", 10, "KAVGA"), ("ZENGİN FAKİR", 10, "ZENGİN")]),
    ("Okulun ilk gününde ne hissedilir?", [("HEYECAN", 44, ""), ("KORKU", 18, ""), ("MUTLULUK", 14, "SEVİNÇ"), ("UYKU", 10, "UYKUSUZLUK"), ("MERAK", 8, ""), ("ÖZLEM", 6, "TATİL ÖZLEMİ")]),
    ("Bir dede ya da ninenin evinde ne bulunur?", [("TESPİH", 22, ""), ("DANTEL", 20, "ÖRTÜ"), ("ŞEKER", 18, "AKİDE ŞEKERİ"), ("KOLONYA", 16, ""), ("ESKİ FOTOĞRAF", 14, "FOTOĞRAF"), ("RADYO", 10, "")]),
    ("Kış akşamı ne içilir?", [("SALEP", 30, ""), ("ÇAY", 26, ""), ("SICAK ÇİKOLATA", 18, "KAKAO"), ("BOZA", 14, ""), ("IHLAMUR", 8, "BİTKİ ÇAYI"), ("ÇORBA", 4, "")]),
    ("Market alışverişinde unutulan?", [("EKMEK", 32, ""), ("SÜT", 22, ""), ("POŞET", 18, "TORBA"), ("YUMURTA", 12, ""), ("TUZ", 8, ""), ("DETERJAN", 8, "")]),
    ("Bir öğretmenin en sık söylediği söz?", [("SESSİZ", 34, "SUSUN SESSİZ OLUN"), ("YERİNE OTUR", 20, "OTUR"), ("ÖDEV", 18, "ÖDEVLERİNİZİ YAPIN"), ("DİKKAT", 12, "BENİ DİNLEYİN"), ("TAHTA", 8, "TAHTAYA KALK"), ("TELEFON", 8, "")]),
    ("Kediler en çok ne yapar?", [("UYUMAK", 40, "UYKU"), ("MIRLAMAK", 18, "MIRILDANMAK"), ("YEMEK", 14, ""), ("OYNAMAK", 12, ""), ("TIRMALAMAK", 10, ""), ("SÜRTÜNMEK", 6, "")]),
    ("Bir Türk sofrasında ekmek dışında hep olan?", [("PİLAV", 26, ""), ("CACIK", 18, "AYRAN YOĞURT"), ("SALATA", 18, ""), ("TURŞU", 14, ""), ("ÇORBA", 14, ""), ("SU", 10, "")]),
    ("Tatile çıkarken unutulan?", [("ŞARJ", 30, "ŞARJ ALETİ"), ("DİŞ FIRÇASI", 22, "FIRÇA"), ("GÜNEŞ KREMİ", 14, "KREM"), ("TERLİK", 12, ""), ("GÖZLÜK", 12, "GÜNEŞ GÖZLÜĞÜ"), ("MAYO", 10, "")]),
    ("Bir Türk babasının en sevdiği şey?", [("FUTBOL", 30, "MAÇ"), ("HABER", 24, "HABERLER TELEVİZYON"), ("ÇAY", 16, ""), ("KUMANDA", 12, ""), ("GAZETE", 10, ""), ("ARABA", 8, "")]),
    ("Kar yağınca ne yapılır?", [("KARTOPU", 40, ""), ("KARDAN ADAM", 30, ""), ("KIZAK", 14, ""), ("FOTOĞRAF", 8, ""), ("OKUL TATİL", 4, "TATİL"), ("SALEP", 4, "")]),
    ("Mutfakta en çok kullanılan baharat?", [("KARABİBER", 26, "BİBER"), ("PUL BİBER", 22, "KIRMIZI BİBER"), ("TUZ", 18, ""), ("KİMYON", 16, ""), ("NANE", 10, ""), ("KEKİK", 8, "")]),
    ("Gece uyuyamayınca ne yapılır?", [("TELEFON", 36, "TELEFONA BAKMAK"), ("KOYUN SAYMAK", 18, "SAYMAK"), ("SU İÇMEK", 12, "SU"), ("KİTAP", 12, "KİTAP OKUMAK"), ("DÜŞÜNMEK", 12, ""), ("DİZİ", 10, "FİLM")]),
    ("Bir Türk düğününde takılan?", [("ÇEYREK", 36, "ÇEYREK ALTIN"), ("BİLEZİK", 22, ""), ("PARA", 18, ""), ("YARIM", 10, "YARIM ALTIN"), ("CUMHURİYET", 8, "TAM ALTIN"), ("SAAT", 6, "")]),
    ("Bir mahallede mutlaka bulunan?", [("BAKKAL", 30, "MARKET"), ("CAMİ", 22, ""), ("BERBER", 16, "KUAFÖR"), ("FIRIN", 14, ""), ("PARK", 10, ""), ("ECZANE", 8, "")]),
    ("Gelin evinde ilk ne pişirilir?", [("ÇORBA", 30, ""), ("PİLAV", 20, ""), ("KAHVE", 18, "TÜRK KAHVESİ"), ("MANTI", 12, ""), ("DOLMA", 10, "SARMA"), ("TATLI", 10, "")]),
    ("Plajda ne yapılır?", [("YÜZMEK", 34, "YÜZME DENİZE GİRMEK"), ("GÜNEŞLENMEK", 26, "BRONZLAŞMAK"), ("KUMDAN KALE", 14, "KUM"), ("VOLEYBOL", 10, "TOP"), ("KİTAP", 8, ""), ("UYUMAK", 8, "")]),
    ("İş yerinde en çok ne yapılır?", [("ÇAY", 26, "ÇAY İÇMEK KAHVE"), ("TOPLANTI", 22, ""), ("E-POSTA", 16, "MAİL EPOSTA"), ("SOHBET", 14, "DEDİKODU"), ("TELEFON", 12, ""), ("SAAT", 10, "SAATE BAKMAK")]),
]


def main():
    out = []
    for i, (soru, cevaplar) in enumerate(S):
        toplam = sum(p for _, p, _ in cevaplar)
        assert len(cevaplar) == 6 and toplam == 100, (soru, toplam)
        out.append({
            'id': i + 1, 'soru': soru,
            'cevaplar': [{'k': k, 'p': p, 'e': _esler(e, k)} for k, p, e in cevaplar],
        })
    print(json.dumps({'surum': 1, 'sorular': out}, ensure_ascii=False, indent=1))


GENEL = {'ETMEK', 'ALTIN', 'BİBER', 'YEMEK', 'MAKİNE', 'BAKMAK', 'İÇMEK', 'KALKMAK', 'OKUMAK'}


def _esler(e, k):
    """Eşler: yazılan ifadenin tamamı + içindeki 4+ harfli kelimeler (kısa ve genel kelimeler tek başına eşleşmesin)."""
    if not e:
        return []
    out = [e] if ' ' in e else []
    for x in e.split(' '):
        if x and (len(x) >= 4 or ' ' not in e) and x != k and x not in out and x not in GENEL:
            out.append(x)
    return out


if __name__ == '__main__':
    main()
