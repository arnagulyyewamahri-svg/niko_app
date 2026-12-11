import os
import json
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen

DILLER = [("Türkçe", "tr", "TR"), ("English", "en", "US"), ("Türkmençe", "tk", "TM"),
          ("Русский", "ru", "RU"), ("Deutsch", "de", "DE"), ("Español", "es", "ES"),
          ("Français", "fr", "FR"), ("العربية", "ar", "SA")]


def kaydol(app, y):
    etiket, Dugme, Kart = y["etiket"], y["Dugme"], y["Kart"]
    YAZI, SOLUK, MOR, BEYAZ, KART = y["YAZI"], y["SOLUK"], y["MOR"], y["BEYAZ"], y["KART"]
    yol = os.path.join(app.user_data_dir, "ayarlar2.json")

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def yaz(d):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)

    ayar = oku()
    ayar.setdefault("dil", 0)

    def dil_adi():
        return DILLER[ayar["dil"]][0]

    def tts_dil():
        try:
            from jnius import autoclass
            Locale = autoclass("java.util.Locale")
            _, kod, ulke = DILLER[ayar["dil"]]
            app.tts.setLanguage(Locale(kod, ulke))
        except Exception:
            pass

    def talimat():
        if ayar["dil"] == 0:
            return ""
        return " Kullaniciya her zaman %s dilinde cevap ver." % dil_adi()

    app.modul_talimat.append(talimat)
    from kivy.clock import Clock
    Clock.schedule_once(lambda dt: tts_dil(), 4)

    # --- anahtar islevleri ---
    def sesli_ac_mi():
        return app.sesli_acik()

    def sesli_cevir():
        with open(app.sesli_dosyasi(), "w") as f:
            f.write("0" if app.sesli_acik() else "1")

    def komut_calistir(metin):
        app.modul_komut(metin, metin.lower())

    def ruh_cevir():
        app.modul_komut("ruh hali " + ("kapat" if ayar.get("ruh", True) else "ac"),
                        "ruh hali " + ("kapat" if ayar.get("ruh", True) else "ac"))
        ayar["ruh"] = not ayar.get("ruh", True)

    def fisilti_cevir():
        acik = ayar.get("fisilti", False)
        app.modul_komut("fısıltı kapat" if acik else "fısıltı", "fısıltı kapat" if acik else "fısıltı")
        ayar["fisilti"] = not acik

    def surekli_cevir():
        app.surekli_degistir()

    def surekli_mi():
        return getattr(app, "surekli", False)

    ANAHTARLAR = [
        ("Sesli cevap", "Niko cevapları sesli okur", sesli_ac_mi, sesli_cevir),
        ("Ruh hâline göre konuşma", "Tonuna göre cevap tarzını ayarlar",
         lambda: ayar.get("ruh", True), ruh_cevir),
        ("Fısıltı modu", "Kısa, sakin ve alçak sesli cevaplar",
         lambda: ayar.get("fisilti", False), fisilti_cevir),
        ("Sürekli sohbet", "Cevaptan sonra mikrofon kendiliğinden açılır",
         surekli_mi, surekli_cevir),
    ]

    ekran = Screen(name="ozellikler")
    k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
    k.add_widget(etiket("Özellikleri Aktif Et", 22, YAZI, "left", dp(44)))
    izgara = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
    izgara.bind(minimum_height=izgara.setter("height"))
    sv = ScrollView()
    sv.add_widget(izgara)
    k.add_widget(sv)
    k.add_widget(Dugme("← Sohbete dön", lambda: app.git("sohbet"), bg=KART,
                       size_hint_y=None, height=dp(48)))
    ekran.add_widget(k)

    def ciz():
        izgara.clear_widgets()
        for ad, acik_, durum_f, degis in ANAHTARLAR:
            acik = bool(durum_f())
            satir = Kart(bg=KART, padding=dp(10), spacing=dp(8), size_hint_y=None, height=dp(72))
            metin = BoxLayout(orientation="vertical")
            metin.add_widget(etiket(ad, 15, YAZI, "left"))
            metin.add_widget(etiket(acik_, 12, SOLUK, "left"))
            satir.add_widget(metin)

            def bas(f=degis):
                try:
                    f()
                    yaz(ayar)
                except Exception as e:
                    app.kutu.add_widget(__import__("kivy.uix.label", fromlist=["Label"]).Label(
                        text="Hata: " + str(e)[:100]))
                ciz()
            satir.add_widget(Dugme("AÇIK" if acik else "KAPALI", bas,
                                   bg=MOR if acik else (0.2, 0.2, 0.25, 1), renk=BEYAZ,
                                   size_hint_x=None, width=dp(86), boyut=13))
            izgara.add_widget(satir)

        izgara.add_widget(etiket("Niko'nun dili", 16, YAZI, "left", dp(40)))
        for i, (ad, kod, ulke) in enumerate(DILLER):
            sec = ayar["dil"] == i

            def sec_dil(n=i):
                ayar["dil"] = n
                yaz(ayar)
                tts_dil()
                ciz()
            izgara.add_widget(Dugme(("✓ " if sec else "") + ad, sec_dil,
                                    bg=MOR if sec else KART, renk=BEYAZ if sec else YAZI,
                                    size_hint_y=None, height=dp(46)))

    ekran.bind(on_pre_enter=lambda *a: ciz())
    app.yonetici.add_widget(ekran)
    app.modul_menu.append(("Özellikleri Aktif Et", lambda: app.git("ozellikler")))
