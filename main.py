import os
import re
import json
import math
import time
import threading
import datetime
import requests
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, RoundedRectangle, Line, Ellipse
from kivy.metrics import dp, sp
from kivy.utils import get_color_from_hex, escape_markup
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.widget import Widget
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.screenmanager import ScreenManager, Screen, NoTransition

API_KEY = "PLACEHOLDER_API_KEY"
URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-lite:generateContent?key=" + API_KEY
KISILIK = "Sen Niko'sun, kullanicinin samimi ve bilgili yapay zeka arkadasisin. Kisa ve anlasilir cevap ver, gereksiz uzatma. Emoji kullanma. Kullanici alarm kurmak, not almak, uygulama acmak ya da Play Store'da aramak isterse ilgili araci kullan."
HAFIZA_LIMIT = 30
EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200d]")

MODLAR = {
    "Sohbet": "Dogal, samimi ve gerektiginde esprili konus.",
    "Ders": "Aciklayici, sabirli ve duzenli ol. Konulari adim adim anlat.",
    "Görev": "Kisa, dogrudan ve cozum odakli ol. Yapilacaklari liste halinde ver.",
    "Gece": "Sakin ve yumusak bir dille konus.",
}
SIRA = list(MODLAR)

_AD = {"type": "OBJECT", "properties": {"ad": {"type": "STRING"}}, "required": ["ad"]}
ARACLAR = [{"function_declarations": [
    {"name": "alarm_kur", "description": "Telefonda alarm kurar",
     "parameters": {"type": "OBJECT", "properties": {
         "saat": {"type": "INTEGER", "description": "0-23 arasi saat"},
         "dakika": {"type": "INTEGER", "description": "0-59 arasi dakika"},
         "mesaj": {"type": "STRING", "description": "alarm etiketi"}},
         "required": ["saat", "dakika"]}},
    {"name": "not_ekle", "description": "Kullanicinin not defterine not ekler",
     "parameters": {"type": "OBJECT", "properties": {"metin": {"type": "STRING"}}, "required": ["metin"]}},
    {"name": "uygulama_ac", "description": "Telefondaki uygulamayi acar: youtube, whatsapp, instagram, telegram, tiktok, chrome, gmail, harita, play store, termux",
     "parameters": _AD},
    {"name": "play_ara", "description": "Play Store'da uygulama arar", "parameters": _AD},
]}]

ZEMIN = get_color_from_hex("#212121")
KART = get_color_from_hex("#2f2f2f")
KART2 = get_color_from_hex("#171717")
MOR = get_color_from_hex("#3b3b3b")
YAZI = get_color_from_hex("#ececec")
SOLUK = get_color_from_hex("#9b9b9b")
BEYAZ = (1, 1, 1, 1)
MOR_ACIK = get_color_from_hex("#ececec")
HALKA = get_color_from_hex("#9b9b9b")

Window.softinput_mode = "resize"
Window.clearcolor = ZEMIN


def etiket(metin, boyut=15, renk=YAZI, h="left", yuk=None):
    l = Label(text=metin, font_size=sp(boyut), color=renk, halign=h, valign="middle")
    l.bind(size=lambda w, s: setattr(w, "text_size", s))
    if yuk:
        l.size_hint_y = None
        l.height = yuk
    return l


def md_temizle(t):
    t = re.sub(r"\*\*(.+?)\*\*", r"\1", t)
    t = re.sub(r"(?m)^\s*#{1,6}\s*", "", t)
    t = re.sub(r"(?m)^(\s*)[\*\-]\s+", r"\1• ", t)
    return t.replace("`", "")


YAZI_BOYUT = [17]


def md_goster(t, benim=False):
    t = escape_markup(t)
    t = re.sub(r"\*\*(.+?)\*\*", r"[b]\1[/b]", t)
    t = re.sub(r"(?m)^(\s*)[\*\-]\s+", r"\1• ", t)
    cikti = []
    for s in t.split("\n"):
        h = s.strip()
        dz = re.sub(r"^#{1,6}\s*", "", h)
        duz = re.sub(r"\[/?b\]", "", dz)
        baslik = dz != h or (duz.endswith(":") and 2 < len(duz) <= 40 and not duz.startswith("•"))
        if baslik and not benim:
            cikti.append("[b][color=#ffffff]" + duz + "[/color][/b]")
        else:
            cikti.append(s)
    return "\n".join(cikti)


class Kart(BoxLayout):
    def __init__(self, bg=KART, radius=4, **kw):
        super().__init__(**kw)
        with self.canvas.before:
            Color(*bg)
            self._r = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(radius)])
        self.bind(pos=self._guncelle, size=self._guncelle)

    def _guncelle(self, *a):
        self._r.pos = self.pos
        self._r.size = self.size


class Dugme(ButtonBehavior, Kart):
    def __init__(self, yazisi, komut, bg=KART, renk=YAZI, boyut=15, **kw):
        super().__init__(bg=bg, **kw)
        self.komut = komut
        self.add_widget(etiket(yazisi, boyut, renk, "center"))

    def on_release(self):
        self.komut()


class Balon(BoxLayout):
    def __init__(self, metin, benim, **kw):
        super().__init__(size_hint_y=None, height=dp(44), **kw)
        kart = Kart(radius=4, bg=MOR if benim else (0, 0, 0, 0), padding=dp(10), size_hint=(0.82, None), height=dp(44))
        et = Label(text=md_goster(EMOJI.sub("", metin), benim), markup=True, line_height=1.3, font_size=sp(YAZI_BOYUT[0]), color=BEYAZ if benim else YAZI,
                   halign="left", valign="top", size_hint_y=None)
        et.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))

        def boyut(w, s):
            w.height = s[1]
            kart.height = s[1] + dp(20)
            self.height = s[1] + dp(20)
        et.bind(texture_size=boyut)
        kart.add_widget(et)
        bosluk = Widget(size_hint_x=0.18)
        if benim:
            self.add_widget(bosluk)
            self.add_widget(kart)
        else:
            self.add_widget(kart)
            self.add_widget(bosluk)


class Ikon(Widget):
    def __init__(self, tur, renk=YAZI, **kw):
        super().__init__(**kw)
        self.tur = tur
        self.renk = renk
        self.bind(pos=self.ciz, size=self.ciz)

    def ciz(self, *a):
        self.canvas.clear()
        s = min(self.width, self.height)
        if s <= 0:
            return
        x0 = self.center_x - s / 2
        y0 = self.center_y - s / 2

        def P(*f):
            out = []
            for i in range(0, len(f), 2):
                out += [x0 + f[i] * s, y0 + f[i + 1] * s]
            return out

        w = dp(1.8)
        t = self.tur
        with self.canvas:
            Color(*self.renk)
            if t == "takvim":
                Line(rounded_rectangle=(x0 + .12 * s, y0 + .1 * s, .76 * s, .72 * s, dp(4)), width=w)
                Line(points=P(.12, .6, .88, .6), width=w)
                Line(points=P(.32, .72, .32, .92), width=w)
                Line(points=P(.68, .72, .68, .92), width=w)
            elif t == "not":
                Line(rounded_rectangle=(x0 + .2 * s, y0 + .1 * s, .6 * s, .8 * s, dp(4)), width=w)
                for yy in (.66, .5, .34):
                    Line(points=P(.32, yy, .68, yy), width=w)
            elif t == "muzik":
                Ellipse(pos=(x0 + .18 * s, y0 + .14 * s), size=(.3 * s, .22 * s))
                Line(points=P(.45, .27, .45, .84), width=w)
                Line(points=P(.45, .84, .82, .74, .82, .58), width=w)
            elif t == "kamera":
                Line(rounded_rectangle=(x0 + .1 * s, y0 + .2 * s, .8 * s, .52 * s, dp(4)), width=w)
                Line(circle=(x0 + .5 * s, y0 + .46 * s, .15 * s), width=w)
                Line(points=P(.32, .72, .4, .86, .6, .86, .68, .72), width=w)
            elif t == "alarm":
                Line(circle=(x0 + .5 * s, y0 + .46 * s, .32 * s), width=w)
                Line(points=P(.5, .46, .5, .66), width=w)
                Line(points=P(.5, .46, .64, .46), width=w)
                Line(points=P(.14, .8, .26, .9), width=w)
                Line(points=P(.86, .8, .74, .9), width=w)
            elif t == "ayar":
                cx = x0 + .5 * s
                cy = y0 + .5 * s
                Line(circle=(cx, cy, .28 * s), width=w)
                Line(circle=(cx, cy, .1 * s), width=w)
                for i in range(8):
                    a = i * math.pi / 4
                    Line(points=[cx + .28 * s * math.cos(a), cy + .28 * s * math.sin(a),
                                 cx + .4 * s * math.cos(a), cy + .4 * s * math.sin(a)], width=w * 1.4)
            elif t == "ev":
                Line(points=P(.1, .5, .5, .88, .9, .5), width=w)
                Line(points=P(.2, .46, .2, .12, .8, .12, .8, .46), width=w)
                Line(points=P(.42, .12, .42, .34, .58, .34, .58, .12), width=w)
            elif t == "hafiza":
                Line(circle=(x0 + .36 * s, y0 + .58 * s, .2 * s), width=w)
                Line(circle=(x0 + .64 * s, y0 + .58 * s, .2 * s), width=w)
                Line(points=P(.5, .4, .5, .12), width=w)
                Line(points=P(.35, .12, .65, .12), width=w)
            elif t == "kisi":
                Line(circle=(x0 + .5 * s, y0 + .7 * s, .16 * s), width=w)
                pts = []
                for i in range(13):
                    a = math.pi * i / 12
                    pts += [x0 + (.5 + .32 * math.cos(a)) * s, y0 + (.1 + .38 * math.sin(a)) * s]
                Line(points=pts, width=w)


class Logo(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.bind(pos=self.ciz, size=self.ciz)

    def ciz(self, *a):
        self.canvas.clear()
        s = min(self.width, self.height)
        if s <= 0:
            return
        cx, cy = self.center_x, self.center_y
        with self.canvas:
            Color(*MOR_ACIK)
            Ellipse(pos=(cx - .34 * s, cy - .34 * s), size=(.68 * s, .68 * s))
            Color(*HALKA)
            Line(circle=(cx, cy, .48 * s), width=dp(1.3))


class Kutu(ButtonBehavior, Kart):
    def __init__(self, tur, ad, komut, bg=KART, boyut=14, **kw):
        super().__init__(bg=bg, orientation="vertical", padding=dp(8), spacing=dp(4), **kw)
        self.komut = komut
        self.add_widget(Ikon(tur, size_hint_y=0.62))
        self.add_widget(etiket(ad, boyut, YAZI, "center"))

    def on_release(self):
        self.komut()


class NikoApp(App):
    def build(self):
        self.title = "Niko"
        self.boyut_yukle()
        self.gecmis = self.yukle()
        self.mod = "Sohbet"
        self.son_niko = None
        kok = BoxLayout(orientation="vertical")
        self.kok = kok
        self._kh = 0
        self.yonetici = ScreenManager(transition=NoTransition())
        self.yonetici.add_widget(self.ana_ekran())
        self.yonetici.add_widget(self.sohbet_ekrani())
        self.yonetici.add_widget(self.not_ekrani())
        self.yonetici.add_widget(self.hafiza_ekrani())
        self.yonetici.add_widget(self.yakinda_ekrani())
        self.yonetici.add_widget(self.ayarlar_ekrani())
        self.yonetici.add_widget(self.profil_ekrani())
        self.geri = Dugme("← Sohbete dön", lambda: self.git("sohbet"), bg=KART2,
                          size_hint_y=None, height=0)
        self.geri.opacity = 0
        kok.add_widget(self.geri)
        kok.add_widget(self.yonetici)
        self.alt = self.alt_menu()
        pass
        Clock.schedule_interval(self.klavye_kontrol, 0.2)
        Window.bind(on_keyboard=self.tus)
        Clock.schedule_once(lambda dt: self.git("sohbet"), 0.5)
        self.modul_komutlar = []
        self.modul_talimat = []
        self.modul_menu = []
        self.modul_yuklu = []
        self.modul_hatalar = []
        self.modul_yukle()
        Clock.schedule_once(self.tani, 3)
        return kok

    # ---------- dosyalar ----------
    def hafiza_dosyasi(self):
        return os.path.join(self.user_data_dir, "hafiza.json")

    def not_dosyasi(self):
        return os.path.join(self.user_data_dir, "notlar.txt")

    def yukle(self):
        try:
            with open(self.hafiza_dosyasi(), "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def kaydet(self):
        try:
            with open(self.hafiza_dosyasi(), "w", encoding="utf-8") as f:
                json.dump(self.gecmis[-100:], f, ensure_ascii=False)
        except Exception:
            pass

    def notlari_oku(self):
        if os.path.exists(self.not_dosyasi()):
            with open(self.not_dosyasi(), "r", encoding="utf-8") as f:
                return [s.strip() for s in f if s.strip()]
        return []

    def notlari_yaz(self, satirlar):
        with open(self.not_dosyasi(), "w", encoding="utf-8") as f:
            for s in satirlar:
                f.write(s + "\n")

    # ---------- gezinme ----------
    def git(self, ad):
        self.yonetici.current = ad
        try:
            self.geri.height = 0 if ad == "sohbet" else dp(44)
            self.geri.opacity = 0 if ad == "sohbet" else 1
        except Exception:
            pass
        if ad == "ayarlar":
            self.ayar_ciz()
        elif ad == "profil":
            self.profil_ciz()
        elif ad == "notlar":
            self.notlari_ciz()
        elif ad == "hafiza":
            self.hafiza_ciz()
        elif ad == "sohbet":
            self.sohbet_goster()
            Clock.schedule_once(lambda dt: self.alta_git(), 0.2)

    def alarm_kutusu(self):
        self.sohbete_gir()
        Clock.schedule_once(lambda dt: setattr(self.girdi, "text", "hatırlat 09:30 "), 0.4)

    def yakinda(self, ad):
        self.yakinda_et.text = ad + "\n\nBu bölüm yakında gelecek."
        self.yonetici.current = "yakinda"

    def sohbete_gir(self):
        self.git("sohbet")
        Clock.schedule_once(lambda dt: setattr(self.girdi, "focus", True), 0.3)

    # ---------- ekranlar ----------
    def ana_ekran(self):
        e = Screen(name="ana")
        k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(12))
        bas = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
        bas.add_widget(Widget())
        bas.add_widget(Logo(size_hint_x=None, width=dp(40)))
        ad = etiket("Niko", 26)
        ad.size_hint_x = None
        ad.width = dp(80)
        bas.add_widget(ad)
        bas.add_widget(Widget())
        k.add_widget(bas)
        sel = Kart(size_hint_y=None, height=dp(64), padding=dp(14))
        sel.add_widget(etiket("Bugün nasıl yardımcı olabilirim?", 16))
        k.add_widget(sel)
        grid = GridLayout(cols=2, spacing=dp(10), size_hint_y=None, height=dp(3 * 100 + 2 * 10))
        grid.add_widget(Kutu("takvim", "Planım", lambda: self.yakinda("Planım")))
        grid.add_widget(Kutu("not", "Notlarım", lambda: self.git("notlar")))
        grid.add_widget(Kutu("muzik", "Müzik", lambda: self.yakinda("Müzik")))
        grid.add_widget(Kutu("kamera", "Fotoğraf", lambda: self.gorsel_ana()))
        grid.add_widget(Kutu("alarm", "Alarm", lambda: self.alarm_kutusu()))
        grid.add_widget(Kutu("ayar", "Ayarlar", lambda: self.git("ayarlar")))
        k.add_widget(grid)
        k.add_widget(Widget())
        k.add_widget(Dugme("Bana bir şey söyle...", self.sohbete_gir, renk=SOLUK,
                           size_hint_y=None, height=dp(52), radius=4))
        e.add_widget(k)
        return e

    def sohbet_ekrani(self):
        e = Screen(name="sohbet")
        k = BoxLayout(orientation="vertical", padding=dp(10), spacing=dp(8))
        ust = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
        ust.add_widget(Dugme("Menü", self.ana_menu, bg=KART, size_hint_x=None, width=dp(80), boyut=14))
        ust.add_widget(Logo(size_hint_x=None, width=dp(34)))
        ust.add_widget(etiket("Niko", 22))
        self.mod_dugme = Dugme(self.mod, self.mod_degistir, bg=MOR, renk=BEYAZ,
                               size_hint_x=None, width=dp(100))
        ust.add_widget(self.mod_dugme)
        k.add_widget(ust)
        ara = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.sus_d = Dugme("Sus", self.sus, boyut=13)
        self.hiz_d = Dugme("Hız 1.0", self.hiz_degistir, boyut=13)
        self.surekli_d = Dugme("Sürekli: kapalı", self.surekli_degistir, boyut=13)
        ara.add_widget(self.sus_d)
        ara.add_widget(self.hiz_d)
        ara.add_widget(self.surekli_d)
        ara.add_widget(Dugme("Görsel", self.gorsel, boyut=13))
        self.kutu = GridLayout(cols=1, size_hint_y=None, spacing=dp(8))
        self.kutu.bind(minimum_height=self.kutu.setter("height"))
        self.kaydir = ScrollView()
        self.kaydir.add_widget(self.kutu)
        k.add_widget(self.kaydir)
        alt = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.girdi = TextInput(hint_text="Yaz...", multiline=False, background_normal="",
                               background_active="", background_color=KART, foreground_color=YAZI,
                               hint_text_color=SOLUK, cursor_color=YAZI, padding=[dp(12), dp(14)])
        self.girdi.bind(on_text_validate=self.gonder)
        self.girdi.bind(focus=self.odak)
        self.arti_d = Dugme("+", self.menu_ac, bg=KART, boyut=26, size_hint_x=None, width=dp(50))
        alt.add_widget(self.arti_d)
        alt.add_widget(self.girdi)
        self.kayit_d = Dugme("Kayıt", self.kayit_degistir, bg=MOR, renk=BEYAZ,
                             size_hint_x=None, width=dp(60))
        alt.add_widget(Dugme("Gönder", lambda: self.gonder(), bg=MOR, renk=BEYAZ,
                             size_hint_x=None, width=dp(90)))
        k.add_widget(alt)
        e.add_widget(k)
        return e

    def not_ekrani(self):
        e = Screen(name="notlar")
        k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))
        k.add_widget(etiket("Notlarım", 24, YAZI, "left", dp(44)))
        self.not_kutu = GridLayout(cols=1, size_hint_y=None, spacing=dp(6))
        self.not_kutu.bind(minimum_height=self.not_kutu.setter("height"))
        sv = ScrollView()
        sv.add_widget(self.not_kutu)
        k.add_widget(sv)
        alt = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
        self.not_girdi = TextInput(hint_text="Yeni not...", multiline=False, background_normal="",
                                   background_active="", background_color=KART, foreground_color=YAZI,
                                   hint_text_color=SOLUK, cursor_color=YAZI, padding=[dp(12), dp(14)])
        alt.add_widget(self.not_girdi)
        alt.add_widget(Dugme("Ekle", self.not_ekle, bg=MOR, renk=BEYAZ, size_hint_x=None, width=dp(80)))
        k.add_widget(alt)
        e.add_widget(k)
        return e

    def hafiza_ekrani(self):
        e = Screen(name="hafiza")
        k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        k.add_widget(etiket("Hafıza", 24, YAZI, "left", dp(44)))
        self.hafiza_bilgi = etiket("", 16, SOLUK, "left", dp(36))
        k.add_widget(self.hafiza_bilgi)
        self.hafiza_sonuc = etiket("", 16, YAZI, "left")
        self.hafiza_sonuc.valign = "top"
        k.add_widget(self.hafiza_sonuc)
        k.add_widget(Dugme("İlk sorum", lambda: self.hafiza_islem("ilk"), size_hint_y=None, height=dp(48)))
        k.add_widget(Dugme("Son sorum", lambda: self.hafiza_islem("son"), size_hint_y=None, height=dp(48)))
        k.add_widget(Dugme("Hafızayı temizle", lambda: self.hafiza_islem("temizle"), size_hint_y=None, height=dp(48)))
        e.add_widget(k)
        return e

    def yakinda_ekrani(self):
        e = Screen(name="yakinda")
        self.yakinda_et = etiket("", 20, YAZI, "center")
        e.add_widget(self.yakinda_et)
        return e

    def alt_menu(self):
        bar = Kart(bg=KART2, radius=0, size_hint_y=None, height=dp(64), padding=[dp(6), dp(4)], spacing=dp(6))
        bar.add_widget(Kutu("ev", "Ana Sayfa", lambda: self.git("ana"), bg=KART2, boyut=12))
        bar.add_widget(Kutu("hafiza", "Hafıza", lambda: self.git("hafiza"), bg=KART2, boyut=12))
        bar.add_widget(Kutu("kisi", "Profil", lambda: self.git("profil"), bg=KART2, boyut=12))
        return bar

    # ---------- notlar ve hafıza ekranı ----------
    def notlari_ciz(self):
        self.not_kutu.clear_widgets()
        satirlar = self.notlari_oku()
        if not satirlar:
            self.not_kutu.add_widget(etiket("Henüz not yok.", 15, SOLUK, "left", dp(40)))
        for i, s in enumerate(satirlar, 1):
            satir = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
            satir.add_widget(etiket(str(i) + ". " + s, 15))
            satir.add_widget(Dugme("Sil", lambda n=i: self.not_sil(n), size_hint_x=None, width=dp(70)))
            self.not_kutu.add_widget(satir)

    def not_ekle(self):
        metin = self.not_girdi.text.strip()
        if metin:
            satirlar = self.notlari_oku()
            satirlar.append(metin)
            self.notlari_yaz(satirlar)
            self.not_girdi.text = ""
            self.notlari_ciz()

    def not_sil(self, no):
        satirlar = self.notlari_oku()
        if 1 <= no <= len(satirlar):
            satirlar.pop(no - 1)
            self.notlari_yaz(satirlar)
        self.notlari_ciz()

    def hafiza_ciz(self):
        self.hafiza_bilgi.text = "Kayıtlı konuşma: " + str(len(self.gecmis))
        self.hafiza_sonuc.text = ""

    def hafiza_islem(self, ne):
        if ne == "temizle":
            self.gecmis = []
            self.kaydet()
            self.hafiza_ciz()
            self.hafiza_sonuc.text = "Hafıza temizlendi."
            return
        if not self.gecmis:
            self.hafiza_sonuc.text = "Henüz konuşma yok."
        elif ne == "ilk":
            self.hafiza_sonuc.text = "İlk sorun:\n" + self.gecmis[0]["u"]
        else:
            self.hafiza_sonuc.text = "Son sorun:\n" + self.gecmis[-1]["u"]

    # ---------- sohbet ----------
    def mikrofon(self):
        try:
            from jnius import autoclass
            from android import activity
            Intent = autoclass("android.content.Intent")
            RI = autoclass("android.speech.RecognizerIntent")
            it = Intent(RI.ACTION_RECOGNIZE_SPEECH)
            it.putExtra(RI.EXTRA_LANGUAGE_MODEL, RI.LANGUAGE_MODEL_FREE_FORM)
            it.putExtra(RI.EXTRA_LANGUAGE, "tr-TR")
            it.putExtra(RI.EXTRA_PROMPT, "Konuş...")
            activity.unbind(on_activity_result=self.ses_sonuc)
            activity.bind(on_activity_result=self.ses_sonuc)
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            act.startActivityForResult(it, 4242)
        except Exception as e:
            self.kutu.add_widget(Balon("Mikrofon açılamadı: " + str(e)[:150], False))

    def ses_sonuc(self, req, res, data):
        Clock.schedule_once(lambda dt: self.ses_isle(req, res, data), 0)

    def ses_isle(self, req, res, data):
        if req != 4242 or res != -1 or data is None:
            return
        try:
            from jnius import autoclass
            RI = autoclass("android.speech.RecognizerIntent")
            liste = data.getStringArrayListExtra(RI.EXTRA_RESULTS)
            if liste is not None and liste.size() > 0:
                self.girdi.text = str(liste.get(0))
                Clock.schedule_once(lambda dt: self.gonder(), 0.2)
        except Exception as e:
            self.kutu.add_widget(Balon("Ses okunamadı: " + str(e)[:150], False))

    def _yaz(self, dugme, metin):
        for c in dugme.children:
            c.text = metin

    def sus(self):
        try:
            self.tts.stop()
        except Exception:
            pass
        self.surekli = False
        self._yaz(self.surekli_d, "Sürekli: kapalı")

    def hiz_degistir(self):
        liste = [0.8, 1.0, 1.2, 1.5]
        simdi = getattr(self, "hiz", 1.0)
        self.hiz = liste[(liste.index(simdi) + 1) % len(liste)] if simdi in liste else 1.0
        self._yaz(self.hiz_d, "Hız " + str(self.hiz))
        try:
            self.tts.setSpeechRate(float(self.hiz))
        except Exception as e:
            self.kutu.add_widget(Balon("Hız ayarlanamadı: " + str(e)[:120], False))

    def surekli_degistir(self):
        self.surekli = not getattr(self, "surekli", False)
        self._yaz(self.surekli_d, "Sürekli: " + ("açık" if self.surekli else "kapalı"))
        if self.surekli:
            self.mikrofon()

    def surekli_devam(self):
        if not getattr(self, "surekli", False):
            return
        self._bekle = 0
        Clock.schedule_interval(self._surekli_kontrol, 0.7)

    def _surekli_kontrol(self, dt):
        self._bekle += 1
        try:
            konusuyor = self.sesli_acik() and self.tts.isSpeaking()
        except Exception:
            konusuyor = False
        if konusuyor and self._bekle < 60:
            return True
        if getattr(self, "surekli", False):
            Clock.schedule_once(lambda d: self.mikrofon(), 0.3)
        return False

    def kayit_degistir(self):
        try:
            if getattr(self, "kayit_acik", False):
                self.kayit_bitir()
                return
            from android.permissions import request_permissions, check_permission, Permission
            if not check_permission(Permission.RECORD_AUDIO):
                request_permissions([Permission.RECORD_AUDIO])
                self.kutu.add_widget(Balon("Mikrofon izni istendi. İzin verdikten sonra Kayıt'a tekrar bas.", False))
                return
            from jnius import autoclass
            MR = autoclass("android.media.MediaRecorder")
            self.kayit_yol = os.path.join(self.user_data_dir, "kayit.aac")
            m = MR()
            m.setAudioSource(1)
            m.setOutputFormat(6)
            m.setAudioEncoder(3)
            m.setAudioSamplingRate(16000)
            m.setAudioEncodingBitRate(64000)
            m.setOutputFile(self.kayit_yol)
            m.prepare()
            m.start()
            self.kayit_m = m
            self.kayit_acik = True
            self._yaz(self.kayit_d, "Dur")
            self.arti_durum(True)
        except Exception as e:
            self.kayit_acik = False
            self.kutu.add_widget(Balon("Kayıt başlamadı: " + str(e)[:150], False))

    def kayit_bitir(self):
        self.kayit_acik = False
        self._yaz(self.kayit_d, "Kayıt")
        self.arti_durum(False)
        try:
            try:
                self.kayit_m.stop()
            finally:
                self.kayit_m.release()
            import base64
            with open(self.kayit_yol, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            self.bekleyen_gorsel = None
            self.sohbet_goster(bekleyen="[Ses notu gönderildi]")
            Clock.schedule_once(lambda dt: self.alta_git(), 0.2)
            threading.Thread(target=self.ses_sor, args=(b64,), daemon=True).start()
        except Exception as e:
            self.kutu.add_widget(Balon("Kayıt gönderilemedi: " + str(e)[:150], False))

    def ses_sor(self, b64):
        simdi = datetime.datetime.now().strftime("%d.%m.%Y saat %H:%M")
        contents = []
        for g in self.gecmis[-HAFIZA_LIMIT:]:
            contents.append({"role": "user", "parts": [{"text": g["u"]}]})
            contents.append({"role": "model", "parts": [{"text": g["n"]}]})
        contents.append({"role": "user", "parts": [
            {"inline_data": {"mime_type": "audio/aac", "data": b64}},
            {"text": "Bu ses kaydını dinle. Söyleneni kullanıcının mesajı kabul edip cevap ver."}]})
        talimat = KISILIK + " " + MODLAR[self.mod] + " Bugunun tarihi ve saati: " + simdi + self.ek_talimat()
        pr = self.profil_oku()
        if pr.get("ad"):
            talimat += " Kullanicinin adi: " + pr["ad"] + "."
        if pr.get("hk"):
            talimat += " Kullanici hakkinda: " + pr["hk"]
        body = {"system_instruction": {"parts": [{"text": talimat}]}, "contents": contents, "tools": ARACLAR}
        cevap = None
        hata = ""
        for deneme in range(3):
            try:
                r = requests.post(self.adres(), json=body, timeout=60).json()
                if "candidates" in r:
                    cevap = self.cevap_ayikla(r)
                    break
                hata = str(r.get("error", {}).get("message", "bilinmeyen"))[:150]
            except Exception as e:
                hata = "Bağlantı hatası: " + str(e)[:150]
            time.sleep(3)
        Clock.schedule_once(lambda dt: self.sonuc_isle("[Ses notu]", cevap, hata), 0)

    def gorsel_ana(self):
        self.git("sohbet")
        Clock.schedule_once(lambda dt: self.gorsel(), 0.3)

    def gorsel(self):
        try:
            from jnius import autoclass
            from android import activity
            Intent = autoclass("android.content.Intent")
            it = Intent(Intent.ACTION_GET_CONTENT)
            it.setType("image/*")
            it.addCategory(Intent.CATEGORY_OPENABLE)
            activity.unbind(on_activity_result=self.gorsel_sonuc)
            activity.bind(on_activity_result=self.gorsel_sonuc)
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            act.startActivityForResult(it, 4343)
        except Exception as e:
            self.kutu.add_widget(Balon("Galeri açılamadı: " + str(e)[:150], False))

    def gorsel_sonuc(self, req, res, data):
        Clock.schedule_once(lambda dt: self.gorsel_isle(req, res, data), 0)

    def gorsel_isle(self, req, res, data):
        if req != 4343 or res != -1 or data is None:
            return
        try:
            import base64
            from jnius import autoclass
            uri = data.getData()
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            cr = act.getContentResolver()
            BF = autoclass("android.graphics.BitmapFactory")
            Opt = autoclass("android.graphics.BitmapFactory$Options")
            o1 = Opt()
            o1.inJustDecodeBounds = True
            BF.decodeStream(cr.openInputStream(uri), None, o1)
            kat = 1
            while max(o1.outWidth, o1.outHeight) / kat > 1600:
                kat *= 2
            o2 = Opt()
            o2.inSampleSize = kat
            bmp = BF.decodeStream(cr.openInputStream(uri), None, o2)
            CF = autoclass("android.graphics.Bitmap$CompressFormat")
            BAOS = autoclass("java.io.ByteArrayOutputStream")
            bos = BAOS()
            bmp.compress(CF.JPEG, 85, bos)
            raw = bytes(bytearray(bos.toByteArray()))
            b64 = base64.b64encode(raw).decode()
            yol = os.path.join(self.user_data_dir, "g_%d.jpg" % int(time.time()))
            with open(yol, "wb") as f:
                f.write(raw)
            self.bekleyen_gorsel = yol
        except Exception as e:
            self.kutu.add_widget(Balon("Görsel okunamadı: " + str(e)[:150], False))
            return
        metin = self.girdi.text.strip() or "Bu görseli detaylı incele ve yorumla."
        self.girdi.text = ""
        self.sohbet_goster(bekleyen="[Görsel] " + metin)
        Clock.schedule_once(lambda dt: self.alta_git(), 0.2)
        threading.Thread(target=self.gorsel_sor, args=(b64, metin), daemon=True).start()

    def gorsel_sor(self, b64, metin):
        simdi = datetime.datetime.now().strftime("%d.%m.%Y saat %H:%M")
        contents = []
        for g in self.gecmis[-HAFIZA_LIMIT:]:
            contents.append({"role": "user", "parts": [{"text": g["u"]}]})
            contents.append({"role": "model", "parts": [{"text": g["n"]}]})
        contents.append({"role": "user", "parts": [
            {"inline_data": {"mime_type": "image/jpeg", "data": b64}},
            {"text": metin + "\n\n(Görseli çok dikkatli ve ayrıntılı incele. Kullanıcının sorusu varsa önce ona doğrudan cevap ver. Sonra şu bölümleri yaz: Genel bakış: görselde ne var, kısaca. Ayrıntılar: nesneler, kişiler, renkler, ortam, görünen tüm yazı ve sayılar. Yorum: ne anlama geliyor, dikkat çeken ya da olağandışı şeyler, bağlam. Öneriler: işe yarar tavsiyeler ya da sonraki adımlar. Soru ya da ödev varsa adım adım çöz. Türkçe yaz. Bölüm başlıklarını düz yazı olarak yaz, yıldız ya da diyez kullanma, listelerde tire kullan.)"}]})
        talimat = KISILIK + " " + MODLAR[self.mod] + " Bugunun tarihi ve saati: " + simdi + self.ek_talimat()
        pr = self.profil_oku()
        if pr.get("ad"):
            talimat += " Kullanicinin adi: " + pr["ad"] + "."
        if pr.get("hk"):
            talimat += " Kullanici hakkinda: " + pr["hk"]
        body = {"system_instruction": {"parts": [{"text": talimat}]}, "contents": contents, "tools": ARACLAR}
        cevap = None
        hata = ""
        for deneme in range(3):
            try:
                r = requests.post(self.adres(), json=body, timeout=90).json()
                if "candidates" in r:
                    cevap = self.cevap_ayikla(r)
                    break
                hata = str(r.get("error", {}).get("message", "bilinmeyen"))[:150]
            except Exception as e:
                hata = "Bağlantı hatası: " + str(e)[:150]
            time.sleep(3)
        Clock.schedule_once(lambda dt: self.sonuc_isle("[Görsel] " + metin, cevap, hata), 0)

    def gorsel_ekle(self, yol):
        if not yol or not os.path.exists(yol):
            return
        satir = BoxLayout(size_hint_y=None, height=dp(210))
        satir.add_widget(Widget(size_hint_x=0.3))
        satir.add_widget(Image(source=yol, size_hint_x=0.7))
        self.kutu.add_widget(satir)

    def boyut_dosyasi(self):
        return os.path.join(self.user_data_dir, "yazi_boyut.txt")

    def boyut_yukle(self):
        try:
            with open(self.boyut_dosyasi()) as f:
                YAZI_BOYUT[0] = int(f.read().strip())
        except Exception:
            YAZI_BOYUT[0] = 17

    def boyut_degistir(self):
        liste = [15, 17, 19, 21]
        s = YAZI_BOYUT[0]
        YAZI_BOYUT[0] = liste[(liste.index(s) + 1) % len(liste)] if s in liste else 17
        try:
            with open(self.boyut_dosyasi(), "w") as f:
                f.write(str(YAZI_BOYUT[0]))
        except Exception:
            pass
        self.ayar_ciz()

    def klavye_kontrol(self, dt):
        try:
            from jnius import autoclass
            Rect = autoclass("android.graphics.Rect")
            r = Rect()
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            act.getWindow().getDecorView().getWindowVisibleDisplayFrame(r)
            kh = int(Window.height - r.bottom)
        except Exception:
            return
        if kh < Window.height * 0.15:
            kh = 0
        if kh != self._kh:
            self._kh = kh
            self.kok.padding = [0, 0, 0, kh]
            if kh:
                Clock.schedule_once(lambda dt: self.alta_git(), 0.15)

    def eylem_satiri(self, g, son):
        satir = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(4))
        b1 = Dugme("Beğen", lambda: None, bg=KART2, boyut=12)
        b2 = Dugme("Beğenme", lambda: None, bg=KART2, boyut=12)
        b1.komut = lambda: self.oyla(g, 1, b1, b2)
        b2.komut = lambda: self.oyla(g, -1, b1, b2)
        satir.add_widget(b1)
        satir.add_widget(b2)
        if son:
            satir.add_widget(Dugme("Tekrar", lambda: self.tekrar(g), bg=KART2, boyut=12))
        satir.add_widget(Dugme("Paylaş", lambda: self.paylas(g), bg=KART2, boyut=12))
        satir.add_widget(Dugme("Sesli", lambda: self.sesli_tekrar(g), bg=KART2, boyut=12))
        self._oy_renk(g, b1, b2)
        return satir

    def _oy_renk(self, g, b1, b2):
        r = g.get("r", 0)
        for b, v in ((b1, 1), (b2, -1)):
            for c in b.children:
                c.color = MOR_ACIK if r == v else YAZI

    def oyla(self, g, v, b1, b2):
        g["r"] = 0 if g.get("r", 0) == v else v
        self.kaydet()
        self._oy_renk(g, b1, b2)

    def tekrar(self, g):
        if not self.gecmis or self.gecmis[-1] is not g:
            return
        soru = g["u"]
        yol = g.get("g")
        self.bekleyen_gorsel = yol if (yol and os.path.exists(yol)) else None
        self.gecmis.pop()
        self.kaydet()
        self.sohbet_goster(bekleyen=soru)
        if self.bekleyen_gorsel:
            import base64
            with open(self.bekleyen_gorsel, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            threading.Thread(target=self.gorsel_sor, args=(b64, soru.replace("[Görsel] ", "")), daemon=True).start()
        else:
            threading.Thread(target=self.sor, args=(soru,), daemon=True).start()
        Clock.schedule_once(lambda dt: self.alta_git(), 0.2)

    def paylas(self, g):
        try:
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            JS = autoclass("java.lang.String")
            metin = re.sub(r"\*\*", "", g["n"])
            metin = re.sub(r"(?m)^\s*#{1,6}\s*", "", metin)
            it = Intent(Intent.ACTION_SEND)
            it.setType("text/plain")
            it.putExtra(Intent.EXTRA_TEXT, metin)
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            act.startActivity(Intent.createChooser(it, JS("Paylaş")))
        except Exception as e:
            self.kutu.add_widget(Balon("Paylaşılamadı: " + str(e)[:150], False))

    def sesli_tekrar(self, g):
        try:
            if self.tts.isSpeaking():
                self.tts.stop()
                return
        except Exception:
            pass
        temiz = re.sub(r"[^\w\s.,!?:;'()%-]", " ", EMOJI.sub("", g["n"]))[:3000]
        self._konus(temiz)

    def arti_durum(self, kayit):
        for c in self.arti_d.children:
            c.text = "Dur" if kayit else "+"
            c.color = (1, 0.45, 0.45, 1) if kayit else YAZI

    def menu_ac(self):
        if getattr(self, "kayit_acik", False):
            self.kayit_degistir()
            return
        from kivy.uix.modalview import ModalView
        self.girdi.focus = False
        m = ModalView(size_hint=(1, None), anchor_y="bottom", background="",
                      background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.5))
        liste = [
            ("Kamera", self.kamera),
            ("Fotoğraf seç", self.gorsel),
            ("Ses kaydı gönder", self.kayit_degistir),
            ("Sesle yaz", self.mikrofon),
            ("Sürekli sohbet: " + ("açık" if getattr(self, "surekli", False) else "kapalı"), self.surekli_degistir),
            ("Konuşma hızı: " + str(getattr(self, "hiz", 1.0)), self.hiz_degistir),
            ("Konuşmayı durdur", self.sus),
        ] + list(self.modul_menu)
        kutu = Kart(bg=KART2, radius=0, orientation="vertical", padding=dp(10), spacing=dp(6))
        for ad, kom in liste:
            kutu.add_widget(Dugme(ad, lambda k=kom: self._menu_calistir(m, k), bg=KART,
                                  size_hint_y=None, height=dp(50)))
        m.height = len(liste) * dp(56) + dp(14)
        m.add_widget(kutu)
        m.open()

    def _menu_calistir(self, m, kom):
        m.dismiss()
        Clock.schedule_once(lambda dt: kom(), 0.15)

    def kamera(self):
        try:
            from jnius import autoclass, cast
            from android import activity
            Intent = autoclass("android.content.Intent")
            MS = autoclass("android.provider.MediaStore")
            Media = autoclass("android.provider.MediaStore$Images$Media")
            CV = autoclass("android.content.ContentValues")
            JS = autoclass("java.lang.String")
            Ver = autoclass("android.os.Build$VERSION")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            cv = CV()
            cv.put(JS("_display_name"), JS("niko_%d.jpg" % int(time.time())))
            cv.put(JS("mime_type"), JS("image/jpeg"))
            if Ver.SDK_INT >= 29:
                cv.put(JS("relative_path"), JS("Pictures/Niko"))
            uri = act.getContentResolver().insert(Media.EXTERNAL_CONTENT_URI, cv)
            if uri is None:
                raise Exception("kamera dosyası oluşturulamadı")
            self._kamera_uri = uri
            it = Intent(MS.ACTION_IMAGE_CAPTURE)
            it.putExtra(MS.EXTRA_OUTPUT, cast("android.os.Parcelable", uri))
            it.addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION | Intent.FLAG_GRANT_READ_URI_PERMISSION)
            activity.unbind(on_activity_result=self.kamera_sonuc)
            activity.bind(on_activity_result=self.kamera_sonuc)
            act.startActivityForResult(it, 4344)
        except Exception as e:
            self.kutu.add_widget(Balon("Kamera açılamadı: " + str(e)[:150], False))

    def kamera_sonuc(self, req, res, data):
        Clock.schedule_once(lambda dt: self.kamera_isle(req, res), 0)

    def kamera_isle(self, req, res):
        if req != 4344:
            return
        uri = getattr(self, "_kamera_uri", None)
        if uri is None:
            return
        if res != -1:
            try:
                from jnius import autoclass
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                act.getContentResolver().delete(uri, None, None)
            except Exception:
                pass
            return

        class _V:
            def getData(s):
                return uri
        self.gorsel_isle(4343, -1, _V())

    def modul_yukle(self):
        import importlib
        yard = dict(etiket=etiket, Dugme=Dugme, Kart=Kart, YAZI=YAZI, SOLUK=SOLUK,
                    MOR=MOR, BEYAZ=BEYAZ, KART=KART, KART2=KART2)
        klasor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "moduller")
        try:
            import pkgutil
            adlar = sorted(m.name for m in pkgutil.iter_modules([klasor])
                           if not m.name.startswith("_"))
            if not adlar:
                try:
                    icerik = os.listdir(klasor)
                except Exception as e2:
                    icerik = ["klasor yok: " + str(e2)[:60]]
                self.modul_hatalar.append("bos: " + klasor[-40:] + " -> " + ",".join(icerik)[:100])
        except Exception as e:
            adlar = []
            self.modul_hatalar.append("klasor: " + str(e)[:80])
        for ad in adlar:
            try:
                importlib.import_module("moduller." + ad).kaydol(self, yard)
                self.modul_yuklu.append(ad)
            except Exception as e:
                self.modul_hatalar.append(ad + ": " + str(e)[:100])

    def ek_talimat(self):
        s = ""
        for f in self.modul_talimat:
            try:
                s += f()
            except Exception:
                pass
        return s

    def modul_komut(self, soru, kucuk):
        if kucuk.strip() in ("modüller", "moduller"):
            c = "Yüklü: " + (", ".join(self.modul_yuklu) or "yok")
            if self.modul_hatalar:
                c += "\nHata: " + " | ".join(self.modul_hatalar)
            self.yerel_cevap(soru, c)
            return True
        for f in self.modul_komutlar:
            try:
                if f(soru, kucuk):
                    return True
            except Exception as e:
                self.yerel_cevap(soru, "Modül hatası: " + str(e)[:100])
                return True
        return False

    def tus(self, pencere, key, *a):
        if key == 27 and self.yonetici.current != "sohbet":
            self.git("sohbet")
            return True
        return False

    def ana_menu(self):
        from kivy.uix.modalview import ModalView
        self.girdi.focus = False
        m = ModalView(size_hint=(1, None), anchor_y="top", background="",
                      background_color=(0, 0, 0, 0), overlay_color=(0, 0, 0, 0.6))

        def yeni():
            self.gecmis = []
            self.kaydet()
            self.sohbet_goster()

        liste = [("Yeni sohbet", yeni),
                 ("Notlarım", lambda: self.git("notlar")),
                 ("Hafıza", lambda: self.git("hafiza")),
                 ("Profil", lambda: self.git("profil")),
                 ("Ayarlar", lambda: self.git("ayarlar"))] + list(self.modul_menu)
        izgara = GridLayout(cols=1, size_hint_y=None, spacing=dp(6), padding=dp(10))
        izgara.bind(minimum_height=izgara.setter("height"))
        for ad, kom in liste:
            izgara.add_widget(Dugme(ad, lambda k=kom: self._menu_calistir(m, k), bg=KART,
                                    size_hint_y=None, height=dp(48)))
        sv = ScrollView()
        sv.add_widget(izgara)
        kapsa = Kart(bg=KART2, radius=0, orientation="vertical")
        kapsa.add_widget(sv)
        m.height = min(len(liste) * dp(54) + dp(24), Window.height * 0.8)
        m.add_widget(kapsa)
        m.open()

    def tani(self, dt):
        try:
            from kivy.uix.popup import Popup
            s = "Yüklü: " + (", ".join(self.modul_yuklu) or "yok")
            s += "\nOrb ekranı: " + ("var" if "orb" in self.yonetici.screen_names else "YOK")
            s += "\nŞu an: " + str(self.yonetici.current)
            if self.modul_hatalar:
                s += "\nHata: " + " | ".join(self.modul_hatalar)
            et = Label(text=s, font_size=sp(14), halign="left", valign="top")
            et.bind(width=lambda w, v: setattr(w, "text_size", (v, None)))
            Popup(title="Niko tanı", content=et, size_hint=(0.92, 0.6)).open()
        except Exception:
            pass

    def mod_degistir(self):
        self.mod = SIRA[(SIRA.index(self.mod) + 1) % len(SIRA)]
        for c in self.mod_dugme.children:
            c.text = self.mod

    def sohbet_goster(self, bekleyen=None, hata=None):
        self.kutu.clear_widgets()
        self.kutu.add_widget(Balon("Merhaba, ben Niko. Ne konuşalım?", False))
        self.son_niko = None
        for g in self.gecmis:
            self.gorsel_ekle(g.get("g"))
            self.kutu.add_widget(Balon(g["u"].replace("[Görsel] ", "") if g.get("g") else g["u"], True))
            self.son_niko = Balon(g["n"], False)
            self.kutu.add_widget(self.son_niko)
            self.kutu.add_widget(self.eylem_satiri(g, g is self.gecmis[-1]))
        if bekleyen:
            self.gorsel_ekle(getattr(self, "bekleyen_gorsel", None))
            self.kutu.add_widget(Balon(bekleyen.replace("[Görsel] ", "") if getattr(self, "bekleyen_gorsel", None) else bekleyen, True))
            self.son_niko = Balon(hata if hata else "Düşünüyorum...", False)
            self.kutu.add_widget(self.son_niko)

    def alta_git(self):
        self.kaydir.scroll_y = 0

    def cevap_basina_git(self):
        w = self.son_niko
        if w is None:
            return
        ch = self.kutu.height
        vh = self.kaydir.height
        if ch <= vh:
            self.kaydir.scroll_y = 1
            return
        ust = (w.y + w.height) - self.kutu.y
        self.kaydir.scroll_y = max(0, min(1, (ust - vh) / float(ch - vh)))

    def yerel_cevap(self, soru, cevap):
        self.gecmis.append({"u": soru, "n": cevap})
        self.kaydet()
        self.sohbet_goster()
        Clock.schedule_once(lambda dt: self.alta_git(), 0.2)

    def gonder(self, *args):
        try:
            self._gonder(*args)
        except Exception as e:
            self.kutu.add_widget(Balon("Hata: " + str(e)[:200], False))

    def _gonder(self, *args):
        self.bekleyen_gorsel = None
        soru = self.girdi.text.strip()
        self.girdi.focus = False
        if not soru:
            return
        self.girdi.text = ""
        kucuk = soru.lower()
        if self.modul_komut(soru, kucuk):
            return

        if kucuk.startswith("not al:"):
            metin = soru.split(":", 1)[1].strip()
            satirlar = self.notlari_oku()
            satirlar.append(metin)
            self.notlari_yaz(satirlar)
            self.yerel_cevap(soru, "Notu kaydettim.")
            return

        if kucuk.startswith("not sil:"):
            try:
                no = int(soru.split(":", 1)[1].strip())
                satirlar = self.notlari_oku()
                silinen = satirlar.pop(no - 1)
                self.notlari_yaz(satirlar)
                cevap = "Sildim: " + silinen
            except Exception:
                cevap = "Geçerli bir not numarası yaz. Örnek: not sil: 2"
            self.yerel_cevap(soru, cevap)
            return

        if kucuk in ("notlarim", "notlarımı göster", "notlarimi goster", "notlarım"):
            satirlar = self.notlari_oku()
            cevap = "\n".join(str(i) + ". " + s for i, s in enumerate(satirlar, 1)) or "Henüz not yok."
            self.yerel_cevap(soru, cevap)
            return

        if kucuk == "ilk sorum":
            cevap = ("İlk sorun: " + self.gecmis[0]["u"]) if self.gecmis else "Henüz başka soru sormadın."
            self.yerel_cevap(soru, cevap)
            return

        if kucuk == "son sorum":
            cevap = ("Son sorun: " + self.gecmis[-1]["u"]) if self.gecmis else "Henüz başka soru sormadın."
            self.yerel_cevap(soru, cevap)
            return

        if "saat" in kucuk and ("kaç" in kucuk or "kac" in kucuk):
            cevap = "Şu an saat " + datetime.datetime.now().strftime("%H:%M") + "."
            self.yerel_cevap(soru, cevap)
            return

        if "tarih" in kucuk or "bugün günlerden" in kucuk:
            cevap = "Bugün " + datetime.datetime.now().strftime("%d.%m.%Y") + "."
            self.yerel_cevap(soru, cevap)
            return

        if kucuk.startswith("hava ") or kucuk == "hava":
            sehir = soru[4:].replace("durumu", "").strip(" :")
            if not sehir:
                self.yerel_cevap(soru, "Şehir yaz. Örnek: hava istanbul")
                return
            self.sohbet_goster(bekleyen=soru)
            threading.Thread(target=self.hizli, args=(soru, "hava", sehir), daemon=True).start()
            return

        m = re.search(r"(\d+[.,]?\d*)\s*(dolar|usd|euro|eur|sterlin|gbp|lira|tl|try)", kucuk)
        if m and ("kac" in kucuk or "kaç" in kucuk or "kur" in kucuk):
            self.sohbet_goster(bekleyen=soru)
            threading.Thread(target=self.hizli, args=(soru, "kur", m), daemon=True).start()
            return

        if kucuk in ("sesli aç", "sesli ac", "sesli kapat"):
            ac = kucuk != "sesli kapat"
            try:
                open(self.sesli_dosyasi(), "w").write("1" if ac else "0")
            except Exception:
                pass
            self.yerel_cevap(soru, "Sesli cevap açıldı." if ac else "Sesli cevap kapatıldı.")
            return

        if kucuk.startswith("hatirlat") or kucuk.startswith("hatırlat") or kucuk.startswith("alarm kur"):
            m = re.search(r"(\d{1,2})[:.](\d{2})", kucuk)
            if not m:
                self.yerel_cevap(soru, "Saati böyle yaz: hatırlat 09:30 sınav")
                return
            mesaj = soru[m.end():].strip(" :") or "Niko hatırlatıcı"
            self.yerel_cevap(soru, self.alarm_kur(int(m.group(1)), int(m.group(2)), mesaj))
            return

        if kucuk.startswith("taksi"):
            self.yerel_cevap(soru, self.play_ara("taksi"))
            return

        if kucuk.endswith(" aç") or kucuk.endswith(" ac"):
            self.yerel_cevap(soru, self.uygulama_ac(kucuk[:-3].strip()))
            return

        if kucuk.endswith(" indir"):
            ad = kucuk[:-6].replace("uygulamasını", "").replace("uygulamasini", "").strip()
            self.yerel_cevap(soru, self.play_ara(ad))
            return

        if kucuk in ("hafizayi temizle", "hafızayı temizle"):
            self.gecmis = []
            self.kaydet()
            self.sohbet_goster()
            return

        self.sohbet_goster(bekleyen=soru)
        Clock.schedule_once(lambda dt: self.alta_git(), 0.2)
        threading.Thread(target=self.sor, args=(soru,), daemon=True).start()

    def sor(self, soru):
        simdi = datetime.datetime.now().strftime("%d.%m.%Y saat %H:%M")
        contents = []
        for g in self.gecmis[-HAFIZA_LIMIT:]:
            contents.append({"role": "user", "parts": [{"text": g["u"]}]})
            contents.append({"role": "model", "parts": [{"text": g["n"]}]})
        contents.append({"role": "user", "parts": [{"text": soru}]})
        talimat = KISILIK + " " + MODLAR[self.mod] + " Bugunun tarihi ve saati: " + simdi + self.ek_talimat()
        pr = self.profil_oku()
        if pr.get("ad"):
            talimat += " Kullanicinin adi: " + pr["ad"] + "."
        if pr.get("hk"):
            talimat += " Kullanici hakkinda: " + pr["hk"]
        body = {"system_instruction": {"parts": [{"text": talimat}]}, "contents": contents, "tools": ARACLAR}
        cevap = None
        hata = ""
        for deneme in range(3):
            try:
                r = requests.post(self.adres(), json=body, timeout=30).json()
                if "candidates" in r:
                    cevap = self.cevap_ayikla(r)
                    break
                hata = str(r.get("error", {}).get("message", "bilinmeyen"))[:150]
            except Exception as e:
                hata = "Bağlantı hatası: " + str(e)[:150]
            time.sleep(3)
        Clock.schedule_once(lambda dt: self.sonuc_isle(soru, cevap, hata), 0)

    def hizli(self, soru, tur, arg):
        try:
            if tur == "hava":
                r = requests.get("https://wttr.in/" + arg + "?format=%C+%t+(hissedilen+%f)&lang=tr", timeout=15)
                cevap = arg.title() + ": " + r.text.strip()
            else:
                miktar = float(arg.group(1).replace(",", "."))
                kodlar = {"dolar": "USD", "usd": "USD", "euro": "EUR", "eur": "EUR",
                          "sterlin": "GBP", "gbp": "GBP", "lira": "TRY", "tl": "TRY", "try": "TRY"}
                kod = kodlar[arg.group(2)]
                hedef = "TRY" if kod != "TRY" else "USD"
                j = requests.get("https://open.er-api.com/v6/latest/" + kod, timeout=15).json()
                kur = j["rates"][hedef]
                cevap = "%g %s = %.2f %s" % (miktar, kod, miktar * kur, hedef)
        except Exception as e:
            cevap = "Bilgi alınamadı: " + str(e)[:100]
        Clock.schedule_once(lambda dt: self.bitir(soru, cevap, ""), 0)

    def cevap_ayikla(self, r):
        self._arac = None
        metin = ""
        for p in r["candidates"][0]["content"].get("parts", []):
            if "functionCall" in p:
                fc = p["functionCall"]
                self._arac = (fc["name"], fc.get("args", {}))
            elif "text" in p:
                metin += p["text"]
        return metin

    def sonuc_isle(self, soru, cevap, hata):
        arac = getattr(self, "_arac", None)
        self._arac = None
        if cevap is not None and arac:
            ad, a = arac
            try:
                if ad == "alarm_kur":
                    cevap = self.alarm_kur(int(a.get("saat", 0)), int(a.get("dakika", 0)),
                                           a.get("mesaj") or "Niko hatırlatıcı")
                elif ad == "not_ekle":
                    s = self.notlari_oku()
                    s.append(str(a.get("metin", "")).strip())
                    self.notlari_yaz(s)
                    cevap = "Notu kaydettim."
                elif ad == "uygulama_ac":
                    cevap = self.uygulama_ac(str(a.get("ad", "")).lower())
                elif ad == "play_ara":
                    cevap = self.play_ara(str(a.get("ad", "")))
                else:
                    cevap = "Bu işlemi bilmiyorum."
            except Exception as e:
                cevap = "İşlem yapılamadı: " + str(e)[:100]
        elif cevap is not None and not cevap.strip():
            cevap = "Tam anlayamadım, tekrar söyler misin?"
        self.bitir(soru, cevap, hata)

    def alarm_kur(self, saat, dakika, mesaj):
        try:
            if saat > 23 or dakika > 59:
                return "Saat geçersiz. Örnek: hatırlat 09:30 sınav"
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            AlarmClock = autoclass("android.provider.AlarmClock")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            it = Intent(AlarmClock.ACTION_SET_ALARM)
            it.putExtra(AlarmClock.EXTRA_HOUR, saat)
            it.putExtra(AlarmClock.EXTRA_MINUTES, dakika)
            it.putExtra(AlarmClock.EXTRA_MESSAGE, mesaj)
            it.putExtra(AlarmClock.EXTRA_SKIP_UI, False)
            act.startActivity(it)
            return "Alarm kuruldu: %02d:%02d - %s" % (saat, dakika, mesaj)
        except Exception as e:
            return "Alarm kurulamadı: " + str(e)[:100]

    def play_ara(self, ad):
        try:
            from urllib.parse import quote
            from jnius import autoclass
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            it = Intent(Intent.ACTION_VIEW, Uri.parse("market://search?q=" + quote(ad) + "&c=apps"))
            act.startActivity(it)
            return "Play Store'da '" + ad + "' aranıyor. İstediğini seçip Yükle'ye bas."
        except Exception as e:
            return "Play Store açılamadı: " + str(e)[:100]

    def uygulama_ac(self, ad):
        paketler = {
            "youtube": "com.google.android.youtube",
            "whatsapp": "com.whatsapp",
            "instagram": "com.instagram.android",
            "telegram": "org.telegram.messenger",
            "tiktok": "com.zhiliaoapp.musically",
            "chrome": "com.android.chrome",
            "gmail": "com.google.android.gm",
            "harita": "com.google.android.apps.maps",
            "haritalar": "com.google.android.apps.maps",
            "play store": "com.android.vending",
            "termux": "com.termux",
        }
        pkg = paketler.get(ad)
        if not pkg:
            return "Bu uygulamayı tanımıyorum. '" + ad + " indir' yazarsan Play Store'da arayabilirim."
        try:
            from jnius import autoclass
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            it = act.getPackageManager().getLaunchIntentForPackage(pkg)
            if it is None:
                return ad.title() + " telefonda kurulu değil. '" + ad + " indir' yaz."
            act.startActivity(it)
            return ad.title() + " açılıyor."
        except Exception as e:
            return "Açılamadı: " + str(e)[:100]

    def sesli_dosyasi(self):
        return os.path.join(self.user_data_dir, "sesli.txt")

    def sesli_acik(self):
        try:
            return open(self.sesli_dosyasi()).read().strip() == "1"
        except Exception:
            return False

    def on_start(self):
        Clock.schedule_once(lambda dt: self.tts_hazirla(), 1)

    def tts_hazirla(self):
        try:
            from jnius import autoclass
            TTS = autoclass("android.speech.tts.TextToSpeech")
            act = autoclass("org.kivy.android.PythonActivity").mActivity
            self.tts = TTS(act, None)
            Clock.schedule_once(lambda dt: self.tts_dil(), 2)
        except Exception as e:
            self.tts_hata = str(e)[:100]

    def tts_dil(self):
        try:
            from jnius import autoclass
            Locale = autoclass("java.util.Locale")
            self.tts_sonuc = self.tts.setLanguage(Locale("tr", "TR"))
        except Exception as e:
            self.tts_hata = str(e)[:100]

    def sesli_oku(self, metin):
        if not self.sesli_acik():
            return
        temiz = re.sub(r"[^\w\s.,!?:;'()%-]", " ", metin)[:3000]
        Clock.schedule_once(lambda dt: self._konus(temiz), 0)

    def _konus(self, temiz):
        try:
            if not hasattr(self, "tts"):
                raise Exception("ses motoru hazir degil " + getattr(self, "tts_hata", ""))
            try:
                r = self.tts.speak(temiz, 0, None)
            except Exception:
                from jnius import autoclass
                Bundle = autoclass("android.os.Bundle")
                r = self.tts.speak(temiz, 0, Bundle(), "niko")
            if r != 0:
                raise Exception("speak kodu %s, dil kodu %s" % (r, getattr(self, "tts_sonuc", "?")))
        except Exception as e:
            self.kutu.add_widget(Balon("Ses hatası: " + str(e)[:150], False))

    def odak(self, w, v):
        self.alt.height = 0 if v else dp(64)
        self.alt.opacity = 0 if v else 1

    def ayarlar_ekrani(self):
        e = Screen(name="ayarlar")
        k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        k.add_widget(etiket("Ayarlar", 24, YAZI, "left", dp(44)))
        self.ayar_bilgi = etiket("", 15, SOLUK, "left", dp(64))
        k.add_widget(self.ayar_bilgi)
        self.anahtar_girdi = TextInput(hint_text="API anahtarını yapıştır", multiline=False, password=True,
                                       background_normal="", background_active="", background_color=KART,
                                       foreground_color=YAZI, hint_text_color=SOLUK, cursor_color=YAZI,
                                       padding=[dp(12), dp(14)], size_hint_y=None, height=dp(48))
        k.add_widget(self.anahtar_girdi)
        k.add_widget(Dugme("Anahtarı kaydet", self.anahtar_kaydet, bg=MOR, renk=BEYAZ, size_hint_y=None, height=dp(48)))
        k.add_widget(Dugme("Anahtarı sil", self.anahtar_sil, size_hint_y=None, height=dp(48)))
        self.ses_dugme = Dugme("", self.ses_degistir, size_hint_y=None, height=dp(48))
        k.add_widget(self.ses_dugme)
        self.boyut_d = Dugme("", self.boyut_degistir, size_hint_y=None, height=dp(48))
        k.add_widget(self.boyut_d)
        k.add_widget(Widget())
        e.add_widget(k)
        return e

    def profil_ekrani(self):
        e = Screen(name="profil")
        k = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))
        k.add_widget(etiket("Profil", 24, YAZI, "left", dp(44)))
        self.pr_ad = TextInput(hint_text="Adın", multiline=False, background_normal="", background_active="",
                               background_color=KART, foreground_color=YAZI, hint_text_color=SOLUK,
                               cursor_color=YAZI, padding=[dp(12), dp(14)], size_hint_y=None, height=dp(48))
        k.add_widget(self.pr_ad)
        self.pr_hk = TextInput(hint_text="Kendin hakkında kısa bir not", multiline=False, background_normal="",
                               background_active="", background_color=KART, foreground_color=YAZI,
                               hint_text_color=SOLUK, cursor_color=YAZI, padding=[dp(12), dp(14)],
                               size_hint_y=None, height=dp(48))
        k.add_widget(self.pr_hk)
        k.add_widget(Dugme("Kaydet", self.profil_kaydet, bg=MOR, renk=BEYAZ, size_hint_y=None, height=dp(48)))
        self.pr_durum = etiket("", 15, SOLUK, "left", dp(40))
        k.add_widget(self.pr_durum)
        k.add_widget(Widget())
        e.add_widget(k)
        return e

    def anahtar_dosyasi(self):
        return os.path.join(self.user_data_dir, "anahtar.txt")

    def kendi_anahtar(self):
        try:
            with open(self.anahtar_dosyasi(), "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return ""

    def adres(self):
        return URL.split("?key=")[0] + "?key=" + (self.kendi_anahtar() or API_KEY)

    def ayar_ciz(self):
        if self.kendi_anahtar():
            self.ayar_bilgi.text = "Kendi anahtarın kullanılıyor (" + str(len(self.kendi_anahtar())) + " karakter)."
        else:
            self.ayar_bilgi.text = "Uygulamaya gömülü anahtar kullanılıyor. Kendi anahtarını girebilirsin."
        self._yaz(self.boyut_d, "Yazı boyutu: " + str(YAZI_BOYUT[0]))
        acik = self.sesli_acik()
        for c in self.ses_dugme.children:
            c.text = "Sesli cevap: " + ("açık" if acik else "kapalı")

    def anahtar_kaydet(self):
        a = self.anahtar_girdi.text.strip()
        if len(a) < 20 or len(a) > 80 or " " in a:
            self.ayar_bilgi.text = "Anahtar geçersiz görünüyor (" + str(len(a)) + " karakter). Bir kez yapıştır."
            return
        with open(self.anahtar_dosyasi(), "w", encoding="utf-8") as f:
            f.write(a)
        self.anahtar_girdi.text = ""
        self.ayar_ciz()

    def anahtar_sil(self):
        try:
            os.remove(self.anahtar_dosyasi())
        except Exception:
            pass
        self.ayar_ciz()

    def ses_degistir(self):
        try:
            with open(self.sesli_dosyasi(), "w") as f:
                f.write("0" if self.sesli_acik() else "1")
        except Exception:
            pass
        self.ayar_ciz()

    def profil_dosyasi(self):
        return os.path.join(self.user_data_dir, "profil.json")

    def profil_oku(self):
        try:
            with open(self.profil_dosyasi(), "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def profil_ciz(self):
        pr = self.profil_oku()
        self.pr_ad.text = pr.get("ad", "")
        self.pr_hk.text = pr.get("hk", "")
        self.pr_durum.text = ""

    def profil_kaydet(self):
        pr = {"ad": self.pr_ad.text.strip()[:40], "hk": self.pr_hk.text.strip()[:300]}
        with open(self.profil_dosyasi(), "w", encoding="utf-8") as f:
            json.dump(pr, f, ensure_ascii=False)
        self.pr_durum.text = "Kaydedildi."

    def bitir(self, soru, cevap, hata):
        gy = getattr(self, "bekleyen_gorsel", None)
        if gy and cevap is not None and soru.startswith("[Görsel]"):
            self.bekleyen_gorsel = None
            self.gecmis.append({"u": soru, "n": cevap, "g": gy})
            self.kaydet()
            self.sohbet_goster()
            Clock.schedule_once(lambda dt: self.cevap_basina_git(), 0.3)
            self.sesli_oku(cevap)
            self.surekli_devam()
            return
        if cevap is not None:
            self.gecmis.append({"u": soru, "n": cevap})
            self.kaydet()
            self.sohbet_goster()
            Clock.schedule_once(lambda dt: self.cevap_basina_git(), 0.3)
            self.sesli_oku(cevap)
            self.surekli_devam()
        else:
            self.sohbet_goster(bekleyen=soru, hata="Hata: " + hata)
            Clock.schedule_once(lambda dt: self.alta_git(), 0.2)


NikoApp().run()
