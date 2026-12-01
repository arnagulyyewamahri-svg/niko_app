import re
import time
from kivy.clock import Clock

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def kaydol(app, y):
    durum = {"olay": None, "bitis": 0, "dk": 0}

    def bitti(dt):
        durum["olay"] = None
        app.git("sohbet")
        app.yerel_cevap("odak", "Odak süren doldu (%d dk). Güzel iş. 5 dakika mola ver." % durum["dk"])
        try:
            app.sesli_oku("Odak süren doldu. Mola ver.")
        except Exception:
            pass

    def komut(soru, kucuk):
        nk = soru.translate(TR).lower().strip().rstrip(".!")
        m = re.match(r"^odak(?:\s+(\d{1,3}))?$", nk)
        if m:
            if durum["olay"] is not None:
                app.yerel_cevap(soru, "Odak zaten açık. 'odak durum' ya da 'odak bitir' yaz.")
                return True
            dk = int(m.group(1) or 25)
            if not 1 <= dk <= 180:
                app.yerel_cevap(soru, "Süre 1 ile 180 dakika arasında olmalı.")
                return True
            durum["dk"] = dk
            durum["bitis"] = time.time() + dk * 60
            durum["olay"] = Clock.schedule_once(bitti, dk * 60)
            app.yerel_cevap(soru, "Odak başladı: %d dakika. Uygulamayı kapatma, telefonu rahat bırak." % dk)
            return True
        if nk in ("odak durum", "odak ne kadar"):
            if durum["olay"] is None:
                app.yerel_cevap(soru, "Açık odak yok. 'odak 25' yaz.")
            else:
                kalan = max(0, int((durum["bitis"] - time.time()) / 60) + 1)
                app.yerel_cevap(soru, "Odak sürüyor, yaklaşık %d dakika kaldı." % kalan)
            return True
        if nk in ("odak bitir", "odak dur", "odak iptal"):
            if durum["olay"] is not None:
                durum["olay"].cancel()
                durum["olay"] = None
                app.yerel_cevap(soru, "Odak iptal edildi.")
            else:
                app.yerel_cevap(soru, "Açık odak yok.")
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Odak 25 dk", lambda: (app.git("sohbet"), app.yerel_cevap("odak", "Başlatmak için 'odak 25' yaz."))))
