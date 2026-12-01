import os
import re
import json
import datetime
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout


def temiz(t):
    t = re.sub(r"\*\*", "", t)
    t = re.sub(r"(?m)^\s*#{1,6}\s*", "", t)
    return re.sub(r"\s+", " ", t).strip()


def kaydol(app, y):
    Dugme, KART2 = y["Dugme"], y["KART2"]
    orig = app.eylem_satiri

    def isaret(b):
        for c in b.children:
            c.text = "Kaydedildi"

    def not_kaydet(g):
        s = app.notlari_oku()
        s.append("Görsel: " + temiz(g["n"])[:250])
        app.notlari_yaz(s)

    def hafiza_kaydet(g):
        p = os.path.join(app.user_data_dir, "bilgi.json")
        try:
            with open(p, "r", encoding="utf-8") as f:
                l = json.load(f)
        except Exception:
            l = []
        l.append({"t": "bilgi", "m": "Görsel: " + temiz(g["n"])[:280],
                  "z": datetime.datetime.now().strftime("%d.%m.%Y")})
        with open(p, "w", encoding="utf-8") as f:
            json.dump(l[-300:], f, ensure_ascii=False)

    def es(g, son):
        satir = orig(g, son)
        if not g.get("g"):
            return satir
        kap = BoxLayout(orientation="vertical", size_hint_y=None, height=dp(72), spacing=dp(4))
        kap.add_widget(satir)
        alt = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
        b1 = Dugme("Notlara kaydet", lambda: None, bg=KART2, boyut=12)
        b2 = Dugme("Hafızaya kaydet", lambda: None, bg=KART2, boyut=12)
        b1.komut = lambda: (not_kaydet(g), isaret(b1))
        b2.komut = lambda: (hafiza_kaydet(g), isaret(b2))
        alt.add_widget(b1)
        alt.add_widget(b2)
        kap.add_widget(alt)
        return kap

    app.eylem_satiri = es
