-- Oyun içeriği: iller, kelimeler, bulmacalar (seviyeler, Günün Şehri, günlük bulmacalar ve gece üretilenler).
-- Tek doğru kaynak olmaya hazırlanır; şimdilik gölge: yayındaki levels.json'u veritabanından aynen üretebildiğimiz
-- her gece doğrulanır. Ham satır (veri) saklanır, böylece dışa aktarım bayt bayt aynı olur; normal tablolar sorgu içindir.
CREATE SCHEMA IF NOT EXISTS oyun;

CREATE TABLE oyun.il (
    plaka          smallint PRIMARY KEY CHECK (plaka BETWEEN 1 AND 81),
    ad             text NOT NULL
);

CREATE TABLE oyun.kelime (
    id             bigserial PRIMARY KEY,
    kelime         text NOT NULL UNIQUE,              -- BÜYÜK harf, Türkçe
    uzunluk        smallint NOT NULL,
    sozlukte       boolean NOT NULL DEFAULT false,    -- levels.json "dictionary" listesinde mi (bonus kelime kabulü)
    sozluk_sira    integer,                           -- dictionary içindeki sırası (dışa aktarım için)
    anlam          text,                              -- uygulamadaki kısa açıklama (ileride)
    ilk_gorulme    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX kelime_uzunluk ON oyun.kelime (uzunluk);

CREATE TABLE oyun.bulmaca (
    id             bigserial PRIMARY KEY,
    kimlik         text NOT NULL UNIQUE,              -- 34.0.0 | sehir:34:0 | gunluk:5 | uretilen:34:2026-12-20:0
    tur            text NOT NULL CHECK (tur IN ('seviye', 'gunun_sehri', 'gunluk')),
    kaynak         text NOT NULL CHECK (kaynak IN ('taban', 'uretilen')),
    il_plaka       smallint REFERENCES oyun.il (plaka),
    grup           smallint,                          -- seviye grubu (tier); Günün Şehri'nde aşama (0 kolay, 1 orta, 2 zor)
    sira           integer NOT NULL,                  -- grup/liste içindeki sıra
    bolum_sira     integer,                           -- levelTiers/dailyCity içinde ilin sırası (dışa aktarım)
    gecerli_gun    date,                              -- üretilen Günün Şehri bulmacasının oynanacağı gün
    harfler        text NOT NULL,
    harf_anahtari  text NOT NULL,                     -- harflerin sıralı hali (aynı harf setini tekrar etmemek için)
    genislik       smallint NOT NULL,
    yukseklik      smallint NOT NULL,
    tohum_id       bigint REFERENCES oyun.kelime (id),
    veri           jsonb NOT NULL,                    -- levels.json'daki ham satır
    aktif          boolean NOT NULL DEFAULT true,     -- tabandan çıkarılan bulmaca false olur (silinmez)
    olusturuldu    timestamptz NOT NULL DEFAULT now(),
    guncellendi    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX bulmaca_il ON oyun.bulmaca (il_plaka, tur, grup, sira);
CREATE INDEX bulmaca_harf_anahtari ON oyun.bulmaca (harf_anahtari);
CREATE INDEX bulmaca_gecerli_gun ON oyun.bulmaca (il_plaka, gecerli_gun) WHERE kaynak = 'uretilen';

CREATE TABLE oyun.bulmaca_kelime (
    bulmaca_id     bigint NOT NULL REFERENCES oyun.bulmaca (id) ON DELETE CASCADE,
    kelime_id      bigint NOT NULL REFERENCES oyun.kelime (id),
    rol            text NOT NULL CHECK (rol IN ('izgara', 'bonus')),
    sira           smallint NOT NULL,
    x              smallint, y smallint, dikey boolean,
    PRIMARY KEY (bulmaca_id, rol, sira)
);
CREATE INDEX bulmaca_kelime_kelime ON oyun.bulmaca_kelime (kelime_id);

-- İçe aktarılan kaynakların özeti: değişmediyse tekrar aktarılmaz.
CREATE TABLE oyun.kaynak_durumu (
    ad             text PRIMARY KEY,                  -- 'taban', 'uretilen'
    ozet           text NOT NULL,
    an             timestamptz NOT NULL DEFAULT now()
);

-- Kelimenin nerelerde kullanıldığı.
CREATE VIEW oyun.kelime_kullanimi AS
SELECT k.kelime, k.uzunluk, k.sozlukte,
       count(b.id) FILTER (WHERE bk.rol = 'izgara') AS izgarada,
       count(b.id) FILTER (WHERE bk.rol = 'bonus') AS bonusta,
       count(DISTINCT b.il_plaka) AS il_sayisi,
       array_agg(DISTINCT b.il_plaka ORDER BY b.il_plaka) FILTER (WHERE b.il_plaka IS NOT NULL) AS iller
FROM oyun.kelime k
LEFT JOIN oyun.bulmaca_kelime bk ON bk.kelime_id = k.id
LEFT JOIN oyun.bulmaca b ON b.id = bk.bulmaca_id AND b.aktif
GROUP BY k.id;
