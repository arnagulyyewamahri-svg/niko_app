import os
import json
import threading
import datetime
import requests
from urllib.parse import quote
from kivy.clock import Clock

GUN = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
      "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
ANAHTAR = ("gunaydin", "brifing", "sabah brifingi", "gun ozeti")


def kaydol(app, y):
    d = app.user_data_dir

    def dosya(ad, varsayilan):
        try:
            with open(os.path.join(d, ad), "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return varsayilan

    def metin_olustur(hava):
        n = datetime.datetime.now()
        s = ["%s, %d %s %d" % (GUN[n.weekday()], n.day, AY[n.month - 1], n.year)]
        if hava:
            s.append("Hava: " + hava)
        bilgi = dosya("bilgi.json", [])
        gorev = [x["m"] for x in bilgi if x.get("t") == "görev"][-5:]
        karar = [x["m"] for x in bilgi if x.get("t") == "karar"][-1:]
        notlar = app.notlari_oku()[-5:]
        pr = dosya("projeler.json", {"aktif": "", "p": {}})
        s.append("\nGörevler:\n" + ("\n".join("- " + g for g in gorev) if gorev else "- yok (hatırla görev: ... ile ekle)"))
        s.append("\nSon notlar:\n" + ("\n".join("- " + x for x in notlar) if notlar else "- yok"))
        if karar:
            s.append("\nSon karar: " + karar[0])
        if pr.get("aktif"):
            s.append("Aktif proje: " + pr["aktif"])
        return "\n".join(s)

    def hava_al(sehir):
        try:
            r = requests.get("https://wttr.in/" + quote(sehir) + "?format=%C+%t&lang=tr", timeout=15)
            m = r.text.strip()[:60]
            return "" if (not m or "<" in m or "Unknown" in m) else sehir.title() + ": " + m
        except Exception:
            return ""

    def is_(soru, sehir):
        metin = metin_olustur(hava_al(sehir))
        Clock.schedule_once(lambda dt, m=metin: app.bitir(soru, m, ""), 0)

    def brif(soru):
        try:
            with open(os.path.join(d, "sehir.txt"), "r", encoding="utf-8") as f:
                sehir = f.read().strip()
        except Exception:
            sehir = ""
        if sehir:
            app.sohbet_goster(bekleyen=soru)
            threading.Thread(target=is_, args=(soru, sehir), daemon=True).start()
        else:
            app.yerel_cevap(soru, metin_olustur(""))

    def komut(soru, kucuk):
        if soru.translate(TR).lower().strip().rstrip(".!") in ANAHTAR:
            brif(soru)
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Sabah brifingi", lambda: (app.git("sohbet"), brif("brifing"))))
