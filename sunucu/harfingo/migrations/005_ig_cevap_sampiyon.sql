-- Yorum cevapları ve haftanın şampiyonları (yayın devrine hazırlık; önce gölgede çalışır).
CREATE TABLE ig.cevap (
    yorum_ig_id    text NOT NULL REFERENCES ig.yorum (ig_id) ON DELETE CASCADE,
    mod            text NOT NULL CHECK (mod IN ('golge', 'canli')),
    kategori       text NOT NULL,           -- ilk, dogru, seri, bb_ilk, bb_dogru, st_ilk, st_dogru, yakin, yanlis, bb_yanlis,
                                            -- soru_diger, genel, atla_link, atla_sure
    mesaj          text,                    -- gönderilen/gönderilecek metin (atla'da boş)
    durum          text NOT NULL CHECK (durum IN ('golge', 'gonderildi', 'atlandi', 'hata')),
    hata           text,
    an             timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (yorum_ig_id, mod)
);
CREATE INDEX cevap_an ON ig.cevap (mod, an);

CREATE TABLE ig.sampiyon (
    hafta          text NOT NULL,           -- ISO hafta, ör. 2026-51
    mod            text NOT NULL CHECK (mod IN ('golge', 'canli')),
    liste          jsonb NOT NULL,          -- [[kullanıcı, puan, doğru], ...]
    durum          text NOT NULL,           -- golge, hazir, paylasildi, bos, hata
    dosya          text,
    ig_medya_id    text,
    an             timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (hafta, mod)
);
