-- Bölüm olaylarına yeni türler: Kelime Tahmin bölümleri ve Bil Bakalım (günlük 5 soru).
ALTER TABLE oyun.bolum_olay DROP CONSTRAINT IF EXISTS bolum_olay_tur_check;
ALTER TABLE oyun.bolum_olay ADD CONSTRAINT bolum_olay_tur_check
    CHECK (tur IN ('seviye', 'gunun_sehri', 'kelime_tahmin', 'bil_bakalim'));
