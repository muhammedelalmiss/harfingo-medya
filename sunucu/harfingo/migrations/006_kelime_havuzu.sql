-- Kelime havuzları: Kelime Tahmin (wordle) ve Düello (duello) cevap listeleri. levels.json'da sözlükten sonra gelen
-- isteğe bağlı alanlar; uygulama yoksa sözlüğü kullanır. Sıra korunur (dışa aktarım bayt bayt aynı olsun).
CREATE TABLE oyun.havuz (
    ad        text     NOT NULL,
    sira      integer  NOT NULL,
    kelime_id integer  NOT NULL REFERENCES oyun.kelime (id),
    PRIMARY KEY (ad, sira)
);
