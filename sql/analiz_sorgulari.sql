-- ITSM süreç analizi sorguları (SQLite).
-- Her sorgu "-- name: <ad>" satırıyla başlar; src/pipeline.py bunları adıyla çalıştırır.

-- name: genel_kpi
SELECT
    COUNT(*)                                              AS toplam_kayit,
    ROUND(AVG(cozum_suresi_saat), 1)                      AS ort_cozum_saat,
    ROUND(100.0 * AVG(sla_ihlali), 1)                     AS sla_ihlal_orani_yuzde,
    ROUND(100.0 * AVG(yeniden_acildi), 1)                 AS yeniden_acilma_orani_yuzde,
    ROUND(100.0 * AVG(ilk_atanan_kategori <> kategori), 1) AS yanlis_yonlendirme_orani_yuzde,
    ROUND(SUM(efor_dk) / 60.0, 0)                         AS toplam_efor_saat
FROM tickets;

-- name: kategori_ozet
SELECT
    kategori,
    atama_grubu,
    COUNT(*)                                               AS kayit_sayisi,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM tickets), 1) AS hacim_payi_yuzde,
    ROUND(AVG(efor_dk), 1)                                 AS ort_efor_dk,
    ROUND(SUM(efor_dk) / 60.0, 1)                          AS toplam_efor_saat,
    ROUND(AVG(cozum_suresi_saat), 1)                       AS ort_cozum_saat,
    ROUND(100.0 * AVG(sla_ihlali), 1)                      AS sla_ihlal_yuzde,
    ROUND(100.0 * AVG(yeniden_atama_sayisi > 0), 1)        AS yeniden_atama_yuzde,
    ROUND(100.0 * AVG(yeniden_acildi), 1)                  AS yeniden_acilma_yuzde
FROM tickets
GROUP BY kategori, atama_grubu
ORDER BY toplam_efor_saat DESC;

-- name: yanlis_yonlendirme_etkisi
-- Darboğaz: ilk atamada yanlış gruba giden kayıtlar ne kadar gecikiyor?
SELECT
    CASE WHEN ilk_atanan_kategori = kategori THEN 'Doğru yönlendirildi' ELSE 'Yanlış yönlendirildi' END AS durum,
    COUNT(*)                               AS kayit_sayisi,
    ROUND(AVG(cozum_suresi_saat), 1)       AS ort_cozum_saat,
    ROUND(AVG(efor_dk), 1)                 AS ort_efor_dk,
    ROUND(100.0 * AVG(sla_ihlali), 1)      AS sla_ihlal_yuzde,
    ROUND(100.0 * AVG(yeniden_acildi), 1)  AS yeniden_acilma_yuzde
FROM tickets
GROUP BY durum;

-- name: aylik_trend
SELECT
    substr(acilis_zamani, 1, 7)        AS ay,
    COUNT(*)                           AS kayit_sayisi,
    ROUND(100.0 * AVG(sla_ihlali), 1)  AS sla_ihlal_yuzde
FROM tickets
GROUP BY ay
ORDER BY ay;

-- name: gun_saat_yogunlugu
-- Pazartesi sabahı şifre yığılması gibi kapasite planlamasına girdi olacak örüntüler.
SELECT
    CAST(strftime('%w', acilis_zamani) AS INTEGER) AS gun_no,
    CAST(strftime('%H', acilis_zamani) AS INTEGER) AS saat,
    kategori,
    COUNT(*) AS kayit_sayisi
FROM tickets
GROUP BY gun_no, saat, kategori;

-- name: oncelik_sla
SELECT
    oncelik,
    sla_hedef_saat,
    COUNT(*)                               AS kayit_sayisi,
    ROUND(AVG(cozum_suresi_saat), 1)       AS ort_cozum_saat,
    ROUND(100.0 * AVG(sla_ihlali), 1)      AS sla_ihlal_yuzde
FROM tickets
GROUP BY oncelik, sla_hedef_saat
ORDER BY oncelik;

-- name: kanal_dagilimi
SELECT kanal, kategori, COUNT(*) AS kayit_sayisi
FROM tickets
GROUP BY kanal, kategori;
