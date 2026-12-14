-- Harfingo Instagram bileşenleri — temel şema.
-- Her bileşen kendi tablolarının sahibidir; diğerleri yalnızca yabancı anahtar ve görünümler üzerinden okur.
--   icerik    : bulmaca                       (ne soruyoruz, cevabı ne)
--   planlama  : paylasim, onay                (ne zaman, hangi dosya, onaylı mı)
--   yayin     : yayin_denemesi                (paylaşım denemeleri: gölge ya da canlı)
--   etkilesim : medya, kullanici, yorum, deneme   (Instagram'daki gerçek gönderiler, yorumlar ve cevap denemeleri)
--   analitik  : medya_metrik, hesap_metrik    (zaman serileri)
CREATE SCHEMA IF NOT EXISTS ig;

-- ---------------- içerik ----------------
CREATE TABLE ig.bulmaca (
    id            bigserial PRIMARY KEY,
    seri          text NOT NULL CHECK (seri IN ('gunun_sorusu', 'bul_bakalim', 'story_sorusu')),
    format        text NOT NULL,                       -- hard, hardstory, bb_harf, bb_emoji, bb_eksik, bb_sehir
    no            integer,                             -- Günün Sorusu / BUL BAKALIM numarası (story sorusunda yok)
    cevap         text NOT NULL,                       -- BÜYÜK harf, ekranda görünen biçim
    cevap_sade    text NOT NULL,                       -- karşılaştırma biçimi (harfingo.metin.sade)
    ipucu         text,
    il_plaka      smallint CHECK (il_plaka BETWEEN 1 AND 81),
    baslik        text,
    veri          jsonb NOT NULL DEFAULT '{}'::jsonb,  -- şablonun tüm alanları (gun.json kaydı)
    kaynak        text NOT NULL,                       -- ör. gun8/gun.json#reel1
    olusturuldu   timestamptz NOT NULL DEFAULT now(),
    guncellendi   timestamptz NOT NULL DEFAULT now(),
    UNIQUE (kaynak)
);
CREATE UNIQUE INDEX bulmaca_seri_no ON ig.bulmaca (seri, no) WHERE no IS NOT NULL;
CREATE INDEX bulmaca_cevap_sade ON ig.bulmaca (cevap_sade);

-- ---------------- planlama ----------------
CREATE TABLE ig.paylasim (
    id             bigserial PRIMARY KEY,
    tarih          date NOT NULL,                      -- Türkiye tarihi
    saat           time NOT NULL,
    planlanan_an   timestamptz NOT NULL,
    tur            text NOT NULL CHECK (tur IN ('story', 'reel', 'post')),
    rol            text NOT NULL CHECK (rol IN ('cevap_story', 'story_sorusu', 'bul_bakalim', 'gunun_sorusu', 'diger')),
    medya_yolu     text NOT NULL,                      -- depo içi yol, ör. gun8/reel1.mp4
    alt_metin      text NOT NULL DEFAULT '',
    aciklama       text NOT NULL DEFAULT '',
    bulmaca_id     bigint REFERENCES ig.bulmaca (id) ON DELETE SET NULL,
    icerik_hash    text NOT NULL,                      -- açıklama + alt + medya dosyasının özeti; değişirse onay sıfırlanır
    kaynak         text NOT NULL,                      -- instagram/gunler/2026-12-15.txt
    iptal          boolean NOT NULL DEFAULT false,     -- plandan çıkarıldı
    olusturuldu    timestamptz NOT NULL DEFAULT now(),
    guncellendi    timestamptz NOT NULL DEFAULT now(),
    UNIQUE (tarih, saat, medya_yolu)
);
CREATE INDEX paylasim_an ON ig.paylasim (planlanan_an) WHERE NOT iptal;

CREATE TABLE ig.onay (
    tarih          date PRIMARY KEY,
    kaynak         text NOT NULL,                      -- 'sohbet' (onay-ek.json), 'telegram:<hafta>', 'buffer' (Buffer'a devredildi)
    plan_hash      text,                               -- Telegram onayında planın özeti
    gecerli        boolean NOT NULL,
    guncellendi    timestamptz NOT NULL DEFAULT now()
);

-- ---------------- yayın ----------------
CREATE TABLE ig.yayin_denemesi (
    id             bigserial PRIMARY KEY,
    paylasim_id    bigint NOT NULL REFERENCES ig.paylasim (id) ON DELETE CASCADE,
    mod            text NOT NULL CHECK (mod IN ('golge', 'canli')),
    durum          text NOT NULL CHECK (durum IN ('deneniyor', 'yayinda', 'hata', 'iptal', 'golge')),
    deneme         smallint NOT NULL DEFAULT 1,
    ig_medya_id    text,
    link           text,
    hata           text,
    neden          text,
    an             timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX yayin_denemesi_paylasim ON ig.yayin_denemesi (paylasim_id, mod, an DESC);
-- Bir paylaşım bir modda en fazla bir kez "yayında"/"gölge" olabilir.
CREATE UNIQUE INDEX yayin_denemesi_tek ON ig.yayin_denemesi (paylasim_id, mod) WHERE durum IN ('yayinda', 'golge');

-- ---------------- etkileşim ----------------
CREATE TABLE ig.medya (
    ig_id          text PRIMARY KEY,
    tur            text,                               -- media_product_type: FEED, REELS, STORY
    caption_ilk    text NOT NULL DEFAULT '',
    permalink      text,
    yayin_an       timestamptz NOT NULL,
    bulmaca_id     bigint REFERENCES ig.bulmaca (id) ON DELETE SET NULL,
    paylasim_id    bigint REFERENCES ig.paylasim (id) ON DELETE SET NULL,
    yorum_sayisi   integer NOT NULL DEFAULT 0,         -- son görülen comments_count (değişince yorumlar çekilir)
    yorumlar_an    timestamptz,                        -- yorumların en son çekildiği an
    son_gorulme    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX medya_yayin_an ON ig.medya (yayin_an DESC);
CREATE INDEX medya_bulmaca ON ig.medya (bulmaca_id);

CREATE TABLE ig.kullanici (
    id             bigserial PRIMARY KEY,
    kullanici_adi  text NOT NULL UNIQUE,               -- küçük harf
    ilk_gorulme    timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ig.yorum (
    ig_id          text PRIMARY KEY,
    medya_ig_id    text NOT NULL REFERENCES ig.medya (ig_id) ON DELETE CASCADE,
    kullanici_id   bigint REFERENCES ig.kullanici (id),
    metin          text NOT NULL,
    an             timestamptz NOT NULL,
    bizden         boolean NOT NULL DEFAULT false,     -- @harfingo'nun kendi yorumu
    alindi         timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX yorum_medya_an ON ig.yorum (medya_ig_id, an);
CREATE INDEX yorum_kullanici ON ig.yorum (kullanici_id, an);

-- Bir yorumun bir bulmacaya göre değerlendirmesi. BUL BAKALIM yorumu aynı gün story sorusunun cevabını da taşıyabilir.
CREATE TABLE ig.deneme (
    yorum_ig_id    text NOT NULL REFERENCES ig.yorum (ig_id) ON DELETE CASCADE,
    bulmaca_id     bigint NOT NULL REFERENCES ig.bulmaca (id) ON DELETE CASCADE,
    sonuc          text NOT NULL CHECK (sonuc IN ('dogru', 'yakin', 'yanlis', 'diger')),
    kullanici_id   bigint NOT NULL REFERENCES ig.kullanici (id),
    an             timestamptz NOT NULL,
    PRIMARY KEY (yorum_ig_id, bulmaca_id)
);
CREATE INDEX deneme_bulmaca ON ig.deneme (bulmaca_id, sonuc, an);
CREATE INDEX deneme_kullanici ON ig.deneme (kullanici_id, an);

-- ---------------- analitik ----------------
CREATE TABLE ig.medya_metrik (
    ig_id          text NOT NULL REFERENCES ig.medya (ig_id) ON DELETE CASCADE,
    an             timestamptz NOT NULL,
    begeni         integer, yorum integer, erisim integer, izlenme integer,
    kaydetme       integer, paylasim integer, toplam_etkilesim integer,
    PRIMARY KEY (ig_id, an)
);
CREATE TABLE ig.hesap_metrik (
    an             timestamptz PRIMARY KEY,
    takipci        integer, takip integer, medya_sayisi integer
);

-- ---------------- görünümler ----------------
-- Her bulmacanın doğru bilenleri, ilk bilen sırası ile.
CREATE VIEW ig.dogru_bilen AS
SELECT d.bulmaca_id, d.kullanici_id, k.kullanici_adi, min(d.an) AS ilk_an,
       rank() OVER (PARTITION BY d.bulmaca_id ORDER BY min(d.an)) AS sira
FROM ig.deneme d JOIN ig.kullanici k ON k.id = d.kullanici_id
WHERE d.sonuc = 'dogru'
GROUP BY d.bulmaca_id, d.kullanici_id, k.kullanici_adi;

-- Bulmaca başına özet: deneyen, bilen, ilk bilen.
CREATE VIEW ig.bulmaca_ozet AS
SELECT b.id AS bulmaca_id, b.seri, b.format, b.no, b.cevap,
       count(DISTINCT d.kullanici_id) FILTER (WHERE d.sonuc <> 'diger') AS deneyen,
       count(DISTINCT d.kullanici_id) FILTER (WHERE d.sonuc = 'dogru') AS bilen,
       (SELECT kullanici_adi FROM ig.dogru_bilen x WHERE x.bulmaca_id = b.id AND x.sira = 1 LIMIT 1) AS ilk_bilen
FROM ig.bulmaca b LEFT JOIN ig.deneme d ON d.bulmaca_id = b.id
GROUP BY b.id;

-- Her medyanın en son metrikleri.
CREATE VIEW ig.medya_son_metrik AS
SELECT DISTINCT ON (m.ig_id) m.*, md.caption_ilk, md.tur, md.yayin_an, md.bulmaca_id
FROM ig.medya_metrik m JOIN ig.medya md USING (ig_id)
ORDER BY m.ig_id, m.an DESC;
