import os
import re
import json
import datetime
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput

KATEGORI = ["bilgi", "kişi", "hedef", "proje", "tercih", "görev", "karar"]
NORM = {"kisi": "kişi", "gorev": "görev"}


def kaydol(app, y):
    etiket, Dugme = y["etiket"], y["Dugme"]
    YAZI, SOLUK, MOR, BEYAZ, KART = y["YAZI"], y["SOLUK"], y["MOR"], y["BEYAZ"], y["KART"]
    yol = os.path.join(app.user_data_dir, "bilgi.json")
    durum = {"kat": 0}

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def yaz(liste):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(liste[-300:], f, ensure_ascii=False)

    def ekle(kat, metin):
        l = oku()
        l.append({"t": kat, "m": metin.strip()[:300],
                  "z": datetime.datetime.now().strftime("%d.%m.%Y")})
        yaz(l)

    def liste_metni():
        l = oku()
        if not l:
            return "Henüz kayıtlı bilgi yok. Örnek: hatırla kişi: Ahmet kuzenim"
        return "\n".join("%d. [%s] %s" % (i, x["t"], x["m"]) for i, x in enumerate(l, 1))

    def komut(soru, kucuk):
        s = soru.strip()
        m = re.match(r"^(?:hatırla|hatirla)\s*(kişi|kisi|hedef|proje|tercih|görev|gorev|karar)?\s*:\s*(.+)$",
                     s, re.I | re.S)
        if m:
            kat = m.group(1).lower() if m.group(1) else "bilgi"
            kat = NORM.get(kat, kat)
            ekle(kat, m.group(2))
            app.yerel_cevap(soru, "Kaydettim (" + kat + ").")
            return True
        m = re.match(r"^karar\s*:\s*(.+)$", s, re.I | re.S)
        if m:
            ekle("karar", m.group(1))
            app.yerel_cevap(soru, "Karar defterine yazdım.")
            return True
        m = re.match(r"^unut\s*:\s*(\d+)$", s, re.I)
        if m:
            l = oku()
            n = int(m.group(1))
            if 1 <= n <= len(l):
                sil_ = l.pop(n - 1)
                yaz(l)
                app.yerel_cevap(soru, "Sildim: " + sil_["m"])
            else:
                app.yerel_cevap(soru, "Geçerli numara yaz. 'hafızam' yazıp numaralara bak.")
            return True
        if kucuk.strip() in ("hafızam", "hafizam", "bilgilerim", "karar defteri", "kararlarım"):
            if kucuk.strip() in ("karar defteri", "kararlarım"):
                l = [x for x in oku() if x["t"] == "karar"]
                cevap = "\n".join("%s - %s" % (x["z"], x["m"]) for x in l) or "Henüz karar yok. Örnek: karar: Her gün 30 dk çalışacağım"
            else:
                cevap = liste_metni()
            app.yerel_cevap(soru, cevap)
            return True
        m = re.match(r"^(?:ara|bul)\s*:\s*(.+)$", s, re.I)
        if m:
            k = m.group(1).strip().lower()
            parca = []
            for x in oku():
                if k in x["m"].lower():
                    parca.append("[" + x["t"] + "] " + x["m"])
            for g in app.gecmis[-100:]:
                if k in (g["u"] + " " + g["n"]).lower():
                    parca.append("Sohbet: " + g["u"][:80])
            parca = parca[-6:]
            app.yerel_cevap(soru, "\n".join(parca) if parca else "'" + k + "' ile ilgili bir şey bulamadım.")
            return True
        return False

    def talimat():
        l = oku()[-30:]
        if not l:
            return ""
        s = "; ".join("[" + x["t"] + "] " + x["m"] for x in l)
        return " Kullanicinin kayitli bilgileri (gerekirse kullan): " + s[:1500]

    # ---- ekran ----
    ekran = Screen(name="hafiza2")
    k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
    k.add_widget(etiket("Hafıza 2.0", 24, YAZI, "left", dp(44)))
    liste_k = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
    liste_k.bind(minimum_height=liste_k.setter("height"))
    sv = ScrollView()
    sv.add_widget(liste_k)
    k.add_widget(sv)

    def ciz():
        liste_k.clear_widgets()
        l = oku()
        if not l:
            liste_k.add_widget(etiket("Henüz kayıt yok.", 15, SOLUK, "left", dp(40)))
        for i, x in enumerate(l, 1):
            satir = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(8))
            satir.add_widget(etiket("%d. [%s] %s" % (i, x["t"], x["m"]), 14))
            satir.add_widget(Dugme("Sil", lambda n=i: sil(n), size_hint_x=None, width=dp(70)))
            liste_k.add_widget(satir)

    def sil(n):
        l = oku()
        if 1 <= n <= len(l):
            l.pop(n - 1)
            yaz(l)
        ciz()

    alt = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    kat_d = Dugme(KATEGORI[0], lambda: degistir(), size_hint_x=None, width=dp(90), boyut=13)

    def degistir():
        durum["kat"] = (durum["kat"] + 1) % len(KATEGORI)
        for c in kat_d.children:
            c.text = KATEGORI[durum["kat"]]

    girdi = TextInput(hint_text="Yeni bilgi...", multiline=False, background_normal="",
                      background_active="", background_color=KART, foreground_color=YAZI,
                      hint_text_color=SOLUK, cursor_color=YAZI, padding=[dp(12), dp(14)])

    def ekle_btn():
        t = girdi.text.strip()
        if t:
            ekle(KATEGORI[durum["kat"]], t)
            girdi.text = ""
            ciz()

    alt.add_widget(kat_d)
    alt.add_widget(girdi)
    alt.add_widget(Dugme("Ekle", ekle_btn, bg=MOR, renk=BEYAZ, size_hint_x=None, width=dp(70)))
    k.add_widget(alt)
    ekran.add_widget(k)
    ekran.bind(on_pre_enter=lambda *a: ciz())

    app.yonetici.add_widget(ekran)
    app.modul_komutlar.append(komut)
    app.modul_talimat.append(talimat)
    app.modul_menu.append(("Hafıza 2.0", lambda: app.git("hafiza2")))
