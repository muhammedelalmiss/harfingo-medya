-- Oyuncu ve büyüme verisi: sunucunun SQLite dosyalarının aynası (gölge; içerik servisi hâlâ SQLite'a yazar).
-- Kişisel veri en azda tutulur: bulut kaydının oyun verisi (veri) kopyalanmaz, yalnızca seviye/puan/sürüm/zaman.
CREATE SCHEMA IF NOT EXISTS oyuncu;
CREATE SCHEMA IF NOT EXISTS buyume;

-- /var/lib/harfingo/oyuncu_durum.db  durum — oyunun gönderdiği ilerleme nabzı (oyuncu başına son durum)
CREATE TABLE oyuncu.durum (
    uid            text PRIMARY KEY,
    ad             text, il smallint, seviye integer, kelime integer, puan bigint, surum text,
    son            timestamptz
);
CREATE INDEX durum_son ON oyuncu.durum (son DESC);

-- Günlük ilerleme: o gün oynayan her oyuncunun gün sonu durumu. SQLite yalnızca son durumu tutar; tarihçe burada birikir.
CREATE TABLE oyuncu.durum_gunluk (
    gun            date NOT NULL,
    uid            text NOT NULL,
    il smallint, seviye integer, kelime integer, puan bigint, surum text,
    son            timestamptz,
    PRIMARY KEY (gun, uid)
);
CREATE INDEX durum_gunluk_uid ON oyuncu.durum_gunluk (uid, gun);

-- /var/lib/harfingo/kayit.db  kayit — bulut kaydı (oyun verisi hariç)
CREATE TABLE oyuncu.kayit (
    uid            text PRIMARY KEY,
    seviye integer, puan bigint, surum text, zaman timestamptz, boyut integer
);

-- /var/lib/harfingo/satin_almalar.db  jeton
CREATE TABLE oyuncu.satin_alma (
    ozet           text PRIMARY KEY, sku text, uid text, siparis text, test boolean, zaman timestamptz
);
CREATE INDEX satin_alma_uid ON oyuncu.satin_alma (uid);

-- /var/lib/harfingo/odul.db
CREATE TABLE oyuncu.odul_kod (
    kod            text PRIMARY KEY, altin integer, adet integer, kullanilan integer, bitis text, aciklama text,
    olusturma      timestamptz
);
CREATE TABLE oyuncu.odul_kullanim (
    kod text NOT NULL, uid text NOT NULL, zaman timestamptz, PRIMARY KEY (kod, uid)
);
CREATE TABLE oyuncu.davet_kodu (
    uid text PRIMARY KEY, kod text, olusturma timestamptz
);
CREATE TABLE oyuncu.davet (
    davetli text PRIMARY KEY, davetci text, zaman timestamptz, odul_hak timestamptz, odul_alindi timestamptz
);
CREATE INDEX davet_davetci ON oyuncu.davet (davetci);

-- /var/lib/harfingo/huni.db  huni — test sayfası/davet hunisi sayaçları
CREATE TABLE buyume.huni (
    gun date NOT NULL, adim text NOT NULL, davet text NOT NULL, sayi integer NOT NULL,
    PRIMARY KEY (gun, adim, davet)
);

-- Ayna durumu: dosya değişmediyse tekrar okunmaz.
CREATE TABLE oyuncu.ayna_durumu (
    kaynak         text PRIMARY KEY,
    imza           text NOT NULL,
    satir          integer NOT NULL,
    an             timestamptz NOT NULL DEFAULT now()
);

-- Günlük aktif oyuncu ve seviye dağılımı.
CREATE VIEW oyuncu.gunluk_ozet AS
SELECT gun, count(*) AS oynayan, round(avg(seviye), 1) AS ort_seviye, max(seviye) AS en_yuksek_seviye,
       count(*) FILTER (WHERE NOT EXISTS (SELECT 1 FROM oyuncu.durum_gunluk o WHERE o.uid = g.uid AND o.gun < g.gun)) AS ilk_gun
FROM oyuncu.durum_gunluk g GROUP BY gun;
