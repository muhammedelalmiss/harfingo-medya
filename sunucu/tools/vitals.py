"""Google Play Android Vitals (Play Developer Reporting API): çökme/donma oranı ve hata kümeleri.
Anahtar: /etc/harfingo/gcp.json (harfingo-sunucu; Play'de "uygulama kalitesi bilgilerini görüntüleme")."""
from datetime import date, timedelta

PAKET = 'com.harfingo.harfingo'
API = 'https://playdeveloperreporting.googleapis.com/v1beta1'
_ot = None


def _oturum():
    global _ot
    if _ot is None:
        from google.oauth2 import service_account
        from google.auth.transport.requests import AuthorizedSession
        cred = service_account.Credentials.from_service_account_file(
            '/etc/harfingo/gcp.json', scopes=['https://www.googleapis.com/auth/playdeveloperreporting'])
        _ot = AuthorizedSession(cred)
    return _ot


def _gun(g: date):
    return {'year': g.year, 'month': g.month, 'day': g.day}


def oran(metrik_seti: str, metrik: str, gun: date):
    """Bir günlük oran (ör. crashRateMetricSet / crashRate). Veri yoksa None."""
    r = _oturum().post(f'{API}/apps/{PAKET}/{metrik_seti}:query', json={
        'timelineSpec': {'aggregationPeriod': 'DAILY', 'startTime': _gun(gun), 'endTime': _gun(gun + timedelta(days=1))},
        'metrics': [metrik, 'distinctUsers']}, timeout=30)
    r.raise_for_status()
    for satir in r.json().get('rows', []):
        m = {x['metric']: x for x in satir.get('metrics', [])}
        if metrik in m:
            v = m[metrik].get('decimalValue', {}).get('value')
            k = m.get('distinctUsers', {}).get('decimalValue', {}).get('value')
            return (float(v) if v is not None else None, int(float(k)) if k else 0)
    return None


def hata_kumeleri(n=5):
    """Son 7 günün en sık hata kümeleri: [(tür, neden, yer, rapor sayısı)]."""
    bit = date.today()
    bas = bit - timedelta(days=7)
    r = _oturum().get(f'{API}/apps/{PAKET}/errorIssues:search', params={
        'interval.startTime.year': bas.year, 'interval.startTime.month': bas.month, 'interval.startTime.day': bas.day,
        'interval.endTime.year': bit.year, 'interval.endTime.month': bit.month, 'interval.endTime.day': bit.day,
        'orderBy': 'errorReportCount desc', 'pageSize': n}, timeout=30)
    r.raise_for_status()
    return [(i.get('type', ''), i.get('cause', '')[:80], i.get('location', '')[:60], int(i.get('errorReportCount', 0)))
            for i in r.json().get('errorIssues', [])]


def hata_listesi(gun=30, n=50):
    """Son N günün hata kümeleri, ham alanlarla (name, type, cause, location, errorReportCount, distinctUsers, issueUri…)."""
    bit = date.today()
    bas = bit - timedelta(days=gun)
    r = _oturum().get(f'{API}/apps/{PAKET}/errorIssues:search', params={
        'interval.startTime.year': bas.year, 'interval.startTime.month': bas.month, 'interval.startTime.day': bas.day,
        'interval.endTime.year': bit.year, 'interval.endTime.month': bit.month, 'interval.endTime.day': bit.day,
        'orderBy': 'errorReportCount desc', 'pageSize': n}, timeout=30)
    r.raise_for_status()
    return r.json().get('errorIssues', [])


def ozet_satirlari():
    s = []
    try:
        # Vitals verisi 1-2 gün gecikmeli gelir: son 4 günün en yenisini göster
        for geri in range(1, 5):
            g = date.today() - timedelta(days=geri)
            c = oran('crashRateMetricSet', 'crashRate', g)
            if c and c[0] is not None:
                a = oran('anrRateMetricSet', 'anrRate', g)
                anr = f' · donma %{a[0] * 100:.2f}' if a and a[0] is not None else ''
                s.append(f'🩺 Çökme oranı ({g.strftime("%d.%m")}): %{c[0] * 100:.2f}{anr} · {c[1]} kullanıcı')
                break
        else:
            s.append('🩺 Çökme verisi henüz yok (Play, yeterli kullanıcı olunca gösterir)')
        k = hata_kumeleri(3)
        if k:
            s.append('🐞 Son 7 günün hataları:')
            s += [f'   • {t.replace("_", " ").lower()} ×{n}: {neden or yer}' for t, neden, yer, n in k]
    except Exception as e:
        s.append(f'🩺 Çökme bilgisi alınamadı ({type(e).__name__})')
    return s
