-- Katılım şartı (tools/ig_kosul.py ile aynı kural): 15.12.2026 TR'den itibaren paylaşılan gönderilerde doğru cevap,
-- ancak aynı gönderide aynı kişinin bir arkadaşını etiketlediği (@kullanıcı; @harfingo ve kendisi hariç) bir yorum
-- varsa geçerlidir. Geçerlilik anı = doğru cevap ile ilk etiketin geç olanı. Eski gönderilerde kural yok.
CREATE OR REPLACE FUNCTION ig.etiketli(metin text, kendi text) RETURNS boolean
LANGUAGE sql IMMUTABLE AS $$
  SELECT EXISTS (SELECT 1 FROM regexp_matches(coalesce(metin, ''), '@([A-Za-z0-9._]{1,30})', 'g') m
                 WHERE lower(m[1]) NOT IN ('harfingo', lower(coalesce(kendi, ''))))
$$;

CREATE OR REPLACE VIEW ig.dogru_bilen AS
WITH d AS (
    SELECT d.bulmaca_id, d.kullanici_id, k.kullanici_adi, d.an, y.medya_ig_id,
           coalesce(md.yayin_an, d.an) >= timestamptz '2026-12-15 00:00:00+03' AS kural
    FROM ig.deneme d
    JOIN ig.kullanici k ON k.id = d.kullanici_id
    JOIN ig.yorum y ON y.ig_id = d.yorum_ig_id
    JOIN ig.medya md ON md.ig_id = y.medya_ig_id
    WHERE d.sonuc = 'dogru'
), g AS (
    SELECT d.*,
           CASE WHEN NOT d.kural THEN d.an
                ELSE (SELECT CASE WHEN min(e.an) IS NULL THEN NULL ELSE greatest(d.an, min(e.an)) END
                      FROM ig.yorum e
                      WHERE e.medya_ig_id = d.medya_ig_id AND e.kullanici_id = d.kullanici_id
                        AND ig.etiketli(e.metin, d.kullanici_adi))
           END AS gecerli_an
    FROM d
)
SELECT bulmaca_id, kullanici_id, kullanici_adi, min(gecerli_an) AS ilk_an,
       rank() OVER (PARTITION BY bulmaca_id ORDER BY min(gecerli_an)) AS sira
FROM g
WHERE gecerli_an IS NOT NULL
GROUP BY bulmaca_id, kullanici_id, kullanici_adi;
