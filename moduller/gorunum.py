import os
import re
import json
import time
import threading
import datetime
import requests
from urllib.parse import quote
from kivy.clock import Clock
from kivy.animation import Animation
from kivy.core.window import Window
from kivy.metrics import dp, sp
from kivy.uix.label import Label

GUN = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
      "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
GECE_K = ("gece moduna gec", "gece modu", "gece mod", "gece temasi", "gece temasi ac")
GUNDUZ_K = ("gunduz moduna gec", "gunduz modu", "gunduz mod", "gece temasi kapat")


def kaydol(app, y):
    d = app.user_data_dir
    sehir_yol = os.path.join(d, "sehir.txt")
    tema_yol = os.path.join(d, "tema.txt")
    hava = {"t": 0, "m": "", "s": ""}

    def oku(p):
        try:
            with open(p, "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return ""

    def yaz(p, t):
        try:
            with open(p, "w", encoding="utf-8") as f:
                f.write(t)
        except Exception:
            pass

    # ---------- gun karti ----------
    kart_et = None
    try:
        for w in app.yonetici.get_screen("ana").walk():
            if isinstance(w, Label) and w.text.startswith("Bugün nasıl"):
                kart_et = w
                break
    except Exception:
        pass
    if kart_et is not None:
        kart_et.font_size = sp(14)
        kart_et.parent.height = dp(120)

    def son_karar():
        try:
            with open(os.path.join(d, "bilgi.json"), "r", encoding="utf-8") as f:
                l = [x for x in json.load(f) if x.get("t") == "karar"]
            return l[-1]["m"][:40] if l else ""
        except Exception:
            return ""

    def kart_yaz():
        if kart_et is None:
            return
        n = datetime.datetime.now()
        h = n.hour
        selam = "İyi geceler" if h < 5 else "Günaydın" if h < 12 else "İyi günler" if h < 18 else "İyi akşamlar"
        try:
            ad = app.profil_oku().get("ad", "")
        except Exception:
            ad = ""
        s1 = selam + (", " + ad if ad else "")
        s2 = "%s, %d %s %d" % (GUN[n.weekday()], n.day, AY[n.month - 1], n.year)
        sehir = oku(sehir_yol)
        if not sehir:
            s3 = "Hava için yaz: şehir: İstanbul"
        elif hava["s"] == sehir and hava["m"]:
            s3 = hava["m"]
        else:
            s3 = "Hava alınıyor..."
        s4 = "%d not" % len(app.notlari_oku())
        kr = son_karar()
        if kr:
            s4 += "  |  Karar: " + kr
        kart_et.text = "\n".join([s1, s2, s3, s4])

    def hava_is(sehir):
        m = ""
        try:
            r = requests.get("https://wttr.in/" + quote(sehir) + "?format=%C+%t&lang=tr", timeout=15)
            m = r.text.strip()[:60]
            if "<" in m or "Unknown" in m or not m:
                m = ""
        except Exception:
            m = ""
        Clock.schedule_once(lambda dt: hava_bitti(sehir, m), 0)

    def hava_bitti(sehir, m):
        if m:
            hava["m"] = sehir.title() + ": " + m
            hava["t"] = time.time()
            hava["s"] = sehir
        kart_yaz()

    def yenile(*a):
        kart_yaz()
        sehir = oku(sehir_yol)
        if sehir and (hava["s"] != sehir or time.time() - hava["t"] > 1800):
            threading.Thread(target=hava_is, args=(sehir,), daemon=True).start()

    try:
        app.yonetici.get_screen("ana").bind(on_pre_enter=yenile)
    except Exception:
        pass
    Clock.schedule_once(yenile, 1.5)

    # ---------- canli kure ----------
    logolar = []
    try:
        for ad_ in ("ana", "sohbet"):
            for w in app.yonetici.get_screen(ad_).walk():
                if type(w).__name__ == "Logo":
                    logolar.append(w)
    except Exception:
        pass

    def nabiz(hizli):
        sure = 0.45 if hizli else 1.8
        alt = 0.4 if hizli else 0.6
        for lg in logolar:
            Animation.cancel_all(lg, "opacity")
            a = Animation(opacity=1.0, duration=sure) + Animation(opacity=alt, duration=sure)
            a.repeat = True
            a.start(lg)

    nabiz(False)

    orig_sg = app.sohbet_goster

    def sg(bekleyen=None, hata=None):
        orig_sg(bekleyen=bekleyen, hata=hata)
        try:
            nabiz(bool(bekleyen) and not hata)
        except Exception:
            pass

    app.sohbet_goster = sg

    # ---------- gece temasi ----------
    gunduz_zemin = tuple(Window.clearcolor)

    def tema(gece, kaydet=True):
        Window.clearcolor = (0.02, 0.025, 0.05, 1) if gece else gunduz_zemin
        k = getattr(app, "kok", None)
        if k is not None:
            k.opacity = 0.8 if gece else 1.0
        if kaydet:
            yaz(tema_yol, "1" if gece else "0")

    Clock.schedule_once(lambda dt: tema(oku(tema_yol) == "1", False), 0.5)

    orig_yc = app.yerel_cevap

    def yc(soru, cevap):
        orig_yc(soru, cevap)
        try:
            nk = soru.translate(TR).lower().strip().rstrip(".!")
            if nk in GECE_K:
                tema(True)
            elif nk in GUNDUZ_K:
                tema(False)
        except Exception:
            pass

    app.yerel_cevap = yc

    # ---------- sehir komutu ----------
    def komut(soru, kucuk):
        m = re.match(r"^(?:şehir|sehir)\s*:\s*(.+)$", soru.strip(), re.I)
        if m:
            yaz(sehir_yol, m.group(1).strip()[:40])
            hava["s"] = ""
            yenile()
            app.yerel_cevap(soru, "Şehir kaydedildi. Ana ekrandaki kartta hava görünecek.")
            return True
        return False

    app.modul_komutlar.append(komut)
