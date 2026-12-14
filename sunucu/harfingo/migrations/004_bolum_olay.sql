-- Bölüm olayları: oyunun gönderdiği başla / bitir / bırak kayıtları (bölüm zorluk ölçümü).
-- Kişisel veri yok: oyun içi misafir kimliği (uid) + bölüm + süre/ipucu/yanlış sayıları.
CREATE TABLE oyun.bolum_olay (
    id             bigserial PRIMARY KEY,
    uid            text NOT NULL,
    olay           text NOT NULL CHECK (olay IN ('basla', 'bitir', 'birak')),
    tur            text NOT NULL CHECK (tur IN ('seviye', 'gunun_sehri')),
    bolum          text,                    -- seviye kimliği (ör. 34.0.1); Günün Şehri'nde boş
    harf_anahtari  text NOT NULL,           -- harflerin sıralı hali: bulmacayı her durumda tanımlar
    plaka          smallint,
    asama          smallint,                -- Günün Şehri aşaması (0 kolay, 1 orta, 2 zor)
    sure_sn        integer,                 -- bu oturumda ekranda geçen süre
    ipucu          smallint,
    yanlis         smallint,
    bulunan        smallint,
    toplam         smallint,
    bonus          smallint,
    devam          boolean,                 -- yarım kalmış bölüme dönüş
    surum          text,
    an             timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX bolum_olay_bolum ON oyun.bolum_olay (tur, bolum, olay);
CREATE INDEX bolum_olay_harf ON oyun.bolum_olay (harf_anahtari, olay);
CREATE INDEX bolum_olay_uid ON oyun.bolum_olay (uid, an);
CREATE INDEX bolum_olay_an ON oyun.bolum_olay (an);

-- Bulmaca başına: başlayan / bitiren kişi, bitirme oranı, bitirenlerin medyan süresi, ortalama ipucu ve yanlış.
CREATE VIEW oyun.bolum_istatistik AS
SELECT o.tur, coalesce(o.bolum, '') AS bolum, o.harf_anahtari, max(o.plaka) AS plaka,
       count(DISTINCT o.uid) FILTER (WHERE o.olay = 'basla') AS baslayan,
       count(DISTINCT o.uid) FILTER (WHERE o.olay = 'bitir') AS bitiren,
       count(DISTINCT o.uid) FILTER (WHERE o.olay = 'birak') AS birakan,
       round(count(DISTINCT o.uid) FILTER (WHERE o.olay = 'bitir')::numeric
             / nullif(count(DISTINCT o.uid) FILTER (WHERE o.olay = 'basla'), 0), 3) AS bitirme_orani,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY o.sure_sn) FILTER (WHERE o.olay = 'bitir') AS medyan_sure_sn,
       round(avg(o.ipucu) FILTER (WHERE o.olay = 'bitir'), 2) AS ort_ipucu,
       round(avg(o.yanlis) FILTER (WHERE o.olay = 'bitir'), 2) AS ort_yanlis,
       max(o.an) AS son
FROM oyun.bolum_olay o
GROUP BY o.tur, coalesce(o.bolum, ''), o.harf_anahtari;
