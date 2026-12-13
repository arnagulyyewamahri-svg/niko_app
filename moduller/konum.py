import re
import threading
import requests
from kivy.clock import Clock

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
FORMAT = "%C+%t+(hissedilen+%f)+nem+%h+ruzgar+%w"


def kaydol(app, y):
    def izin_var():
        from android.permissions import check_permission, request_permissions, Permission
        if check_permission(Permission.ACCESS_COARSE_LOCATION):
            return True
        request_permissions([Permission.ACCESS_COARSE_LOCATION])
        return False

    def konum():
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        lm = act.getSystemService("location")
        for p in ("network", "passive", "gps"):
            try:
                l = lm.getLastKnownLocation(p)
            except Exception:
                l = None
            if l is not None:
                return l.getLatitude(), l.getLongitude()
        return None

    def is_(soru, yer, kaynak):
        cevap, hata = None, ""
        try:
            r = requests.get("https://wttr.in/%s?format=%s&lang=tr" % (yer, FORMAT), timeout=20)
            m = r.text.strip()[:120]
            if not m or "<" in m or "Unknown" in m:
                hata = "Hava bilgisi alınamadı."
            else:
                cevap = "Hava (%s): %s" % (kaynak, m)
        except Exception as e:
            hata = "Bağlantı hatası: " + str(e)[:100]
        Clock.schedule_once(lambda dt: app.bitir(soru, cevap, hata), 0)

    def komut(soru, kucuk):
        nk = soru.translate(TR).lower().strip().rstrip("?.! ")
        if not re.match(r"^(bugun )?hava( durumu| nasil)?( nasil)?$", nk):
            return False
        yer, kaynak = "", "yaklaşık konum"
        try:
            if izin_var():
                k = konum()
                if k:
                    yer, kaynak = "%.3f,%.3f" % k, "konumun"
        except Exception:
            pass
        app.sohbet_goster(bekleyen=soru)
        threading.Thread(target=is_, args=(soru, yer, kaynak), daemon=True).start()
        return True

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Hava (konum)", lambda: (app.git("sohbet"),
                           app.yerel_cevap("hava", "Yazman yeterli: hava"))))
