import os
import re
import json
import time
import threading
import requests
from kivy.clock import Clock

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
DILLER = {
    "ingilizce": ("İngilizce", "en", "US"), "turkce": ("Türkçe", "tr", "TR"),
    "rusca": ("Rusça", "ru", "RU"), "almanca": ("Almanca", "de", "DE"),
    "ispanyolca": ("İspanyolca", "es", "ES"), "fransizca": ("Fransızca", "fr", "FR"),
    "arapca": ("Arapça", "ar", "SA"), "italyanca": ("İtalyanca", "it", "IT"),
    "cince": ("Çince", "zh", "CN"), "japonca": ("Japonca", "ja", "JP"),
    "korece": ("Korece", "ko", "KR"), "turkmence": ("Türkmençe", "tk", "TM"),
}
VARSAYILAN = [("tr", "TR"), ("en", "US"), ("tk", "TM"), ("ru", "RU"),
              ("de", "DE"), ("es", "ES"), ("fr", "FR"), ("ar", "SA")]


def kaydol(app, y):
    def tts_dil(kod, ulke):
        from jnius import autoclass
        Locale = autoclass("java.util.Locale")
        app.tts.setLanguage(Locale(kod, ulke))

    def eski_dil():
        try:
            with open(os.path.join(app.user_data_dir, "ayarlar2.json"), "r", encoding="utf-8") as f:
                return VARSAYILAN[int(json.load(f).get("dil", 0))]
        except Exception:
            return ("tr", "TR")

    def konus(metin, kod, ulke):
        try:
            tts_dil(kod, ulke)
            temiz = re.sub(r"[^\w\s.,!?:;'()%-]", " ", metin)[:1500]
            app._konus(temiz)
            k, u = eski_dil()
            Clock.schedule_once(lambda dt: tts_dil(k, u), 15)
        except Exception:
            pass

    def bitti(soru, cevap, hata, kod, ulke):
        if cevap:
            app.gecmis.append({"u": soru, "n": cevap})
            app.kaydet()
            app.sohbet_goster()
            Clock.schedule_once(lambda dt: app.cevap_basina_git(), 0.3)
            konus(cevap, kod, ulke)
        else:
            app.sohbet_goster(bekleyen=soru, hata="Hata: " + hata)
            Clock.schedule_once(lambda dt: app.alta_git(), 0.2)

    def is_(soru, dil_adi, metin, kod, ulke):
        body = {"system_instruction": {"parts": [{"text": "Sen bir çevirmensin. Sadece çeviriyi yaz, açıklama ya da tırnak ekleme."}]},
                "contents": [{"role": "user", "parts": [{"text": "Şu metni %s diline çevir:\n%s" % (dil_adi, metin)}]}]}
        cevap, hata = None, ""
        for _ in range(3):
            try:
                r = requests.post(app.adres(), json=body, timeout=30).json()
                if "candidates" in r:
                    cevap = "".join(p.get("text", "") for p in r["candidates"][0]["content"].get("parts", [])).strip()
                    break
                hata = str(r.get("error", {}).get("message", "bilinmeyen"))[:150]
            except Exception as e:
                hata = "Bağlantı hatası: " + str(e)[:120]
            time.sleep(2)
        Clock.schedule_once(lambda dt: bitti(soru, cevap, hata, kod, ulke), 0)

    def komut(soru, kucuk):
        nk = soru.translate(TR)
        m = re.match(r"^(?:cevir|ceviri)\s*:\s*([^:]+?)\s*:\s*(.+)$", nk, re.I | re.S)
        if not m:
            if re.match(r"^(?:cevir|ceviri)\s*:", nk, re.I):
                app.yerel_cevap(soru, "Şöyle yaz: çevir: İngilizce: nasılsın")
                return True
            return False
        dil = m.group(1).strip().lower()
        if dil not in DILLER:
            app.yerel_cevap(soru, "Bu dili bilmiyorum. Şunlardan biri: " + ", ".join(v[0] for v in DILLER.values()))
            return True
        ad, kod, ulke = DILLER[dil]
        metin = soru.split(":", 2)[2].strip()
        app.sohbet_goster(bekleyen=soru)
        Clock.schedule_once(lambda dt: app.alta_git(), 0.2)
        threading.Thread(target=is_, args=(soru, ad, metin, kod, ulke), daemon=True).start()
        return True

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Çeviri", lambda: (app.git("sohbet"), app.yerel_cevap(
        "çeviri", "Şöyle yaz: çevir: İngilizce: nasılsın"))))
