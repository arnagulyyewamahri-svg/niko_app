import math
import random
import time
import datetime
import threading
import requests
from urllib.parse import quote
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import (Color, Ellipse, Line, Mesh, PushMatrix, PopMatrix,
                           Rotate, Rectangle, RoundedRectangle)
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

GUN = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]
AY = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
      "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]
LAV = (0.92, 0.9, 1, 1)


class Panel(BoxLayout):
    def __init__(self, renk=(0.09, 0.06, 0.18, 0.72), kenar=(0.55, 0.42, 1, 0.5), radius=14, **kw):
        super().__init__(**kw)
        self._rad = dp(radius)
        with self.canvas.before:
            Color(*renk)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._rad])
            Color(*kenar)
            self._ln = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._rad), width=dp(1))
        self.bind(pos=self._g, size=self._g)

    def _g(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._ln.rounded_rectangle = (self.x, self.y, self.width, self.height, self._rad)


class Cam(ButtonBehavior, Panel):
    def __init__(self, yazi, komut, boyut=14, **kw):
        super().__init__(**kw)
        self.komut = komut
        self.add_widget(Label(text=yazi, font_size=sp(boyut), color=LAV))

    def on_release(self):
        self.komut()


class Orb(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.t = 0.0
        self.durum = "bekle"
        self.komut = None
        self.bind(pos=self.ciz, size=self.ciz)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self.komut:
            self.komut()
            return True
        return super().on_touch_down(touch)

    def ciz(self, *a):
        self.canvas.clear()
        s = min(self.width, self.height)
        if s <= 0:
            return
        cx, cy = self.center_x, self.center_y + s * 0.04
        t = self.t
        d = self.durum
        hiz = {"bekle": 0.5, "dinle": 1.4, "dusun": 3.0, "konus": 1.8}.get(d, 0.5)
        r = s * 0.30 * (1 + 0.03 * math.sin(t * (1.2 if d == "bekle" else 3.0)))
        with self.canvas:
            for i in range(8):
                rr = r * (1.9 - i * 0.11)
                Color(0.40, 0.30, 0.95, 0.03 + (0.015 if d != "bekle" else 0))
                Ellipse(pos=(cx - rr, cy - rr), size=(rr * 2, rr * 2))
            for w_, a in ((1.7, .30), (1.35, .45), (1.0, .6)):
                fw = r * w_ * 2
                fh = fw * 0.16
                Color(0.55, 0.42, 1, a * 0.7)
                Line(ellipse=(cx - fw / 2, cy - r * 1.45 - fh / 2, fw, fh), width=dp(1.1))
            Color(0.02, 0.015, 0.07, 1)
            Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            for i in range(7):
                rr = r * (0.97 - i * 0.12)
                Color(0.35, 0.22, 0.85, 0.10)
                Ellipse(pos=(cx - rr + r * 0.06, cy - rr - r * 0.08), size=(rr * 2, rr * 2))
            Color(1, 1, 1, 0.10)
            Ellipse(pos=(cx - r * 0.62, cy + r * 0.18), size=(r * 0.55, r * 0.32))
            Color(0.62, 0.5, 1, 0.9)
            Line(circle=(cx, cy, r), width=dp(1.1))
            sz = r * (0.55 + 0.06 * math.sin(t * 2.0 * hiz + 1))
            Color(0.7, 0.55, 1, 0.22)
            Ellipse(pos=(cx - r * 0.3, cy - r * 0.3), size=(r * 0.6, r * 0.6))
            v = [cx, cy, 0, 0]
            for i in range(9):
                ang = math.pi / 4 * i
                rad = sz if i % 2 == 0 else sz * 0.16
                v += [cx + rad * math.cos(ang), cy + rad * math.sin(ang), 0, 0]
            Color(0.88, 0.82, 1, 1)
            Mesh(vertices=v, indices=list(range(10)), mode="triangle_fan")
            if d == "dinle":
                for k in range(3):
                    ph = (t * 0.7 + k / 3.0) % 1.0
                    rr = r * (1.05 + 0.85 * ph)
                    Color(0.7, 0.55, 1, 0.55 * (1 - ph))
                    Line(circle=(cx, cy, rr), width=dp(1.2))
            elif d == "konus":
                pts = []
                gen = 0.5 + 0.5 * math.sin(t * 3.1)
                for i in range(61):
                    ang = 2 * math.pi * i / 60
                    rr = r * 1.12 + r * 0.06 * gen * math.sin(9 * ang + t * 6)
                    pts += [cx + rr * math.cos(ang), cy + rr * math.sin(ang)]
                Color(0.75, 0.6, 1, 0.85)
                Line(points=pts, width=dp(1.3))
            PushMatrix()
            Rotate(angle=-18 + (5 * math.sin(t * 0.8) if d != "bekle" else 0), origin=(cx, cy))
            rw, rh = r * 2.9, r * 0.95
            Color(0.65, 0.52, 1, 0.9)
            Line(ellipse=(cx - rw / 2, cy - rh / 2, rw, rh), width=dp(1.2))
            p = t * hiz
            bx = cx + rw / 2 * math.cos(p)
            by = cy + rh / 2 * math.sin(p)
            Color(0.7, 0.55, 1, 0.35)
            Ellipse(pos=(bx - dp(7), by - dp(7)), size=(dp(14), dp(14)))
            Color(1, 1, 1, 1)
            Ellipse(pos=(bx - dp(3), by - dp(3)), size=(dp(6), dp(6)))
            PopMatrix()


def kaydol(app, y):
    Clock.schedule_once(lambda dt: _kur(app, y), 0.1)


def _kur(app, y):
    try:
        _kur2(app, y)
    except Exception as e:
        app.modul_hatalar.append("orb: " + str(e)[:100])


def _kur2(app, y):
    etiket, YAZI, SOLUK = y["etiket"], y["YAZI"], y["SOLUK"]
    durum = {"dinle": 0, "dusun": 0, "konus": False, "say": 0, "olay": None,
             "hava_t": 0, "hava_m": "", "hava_s": ""}

    ekran = Screen(name="orb")
    kok = BoxLayout(orientation="vertical", padding=[dp(14), dp(8), dp(14), dp(8)], spacing=dp(8))

    # ---------- arka plan ----------
    def zemin(*a):
        c = ekran.canvas.before
        c.clear()
        with c:
            Color(0.02, 0.012, 0.06, 1)
            Rectangle(pos=ekran.pos, size=ekran.size)
            rnd = random.Random(7)
            for i in range(50):
                x = ekran.x + rnd.random() * ekran.width
                yy = ekran.y + rnd.random() * ekran.height
                sz = rnd.choice((dp(1), dp(1.5), dp(2)))
                Color(0.8, 0.75, 1, rnd.uniform(0.15, 0.6))
                Ellipse(pos=(x, yy), size=(sz, sz))
            for i in range(8):
                Color(0.35, 0.2, 0.8, 0.03)
                Rectangle(pos=(ekran.x, ekran.y), size=(ekran.width, ekran.height * 0.03 * (i + 1)))
    ekran.bind(pos=zemin, size=zemin)

    # ---------- ust ----------
    ust = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
    ad_k = BoxLayout(orientation="vertical")
    ad_k.add_widget(etiket("Niko", 24, LAV, "left"))
    ad_k.add_widget(etiket("Her zaman yanında", 12, SOLUK, "left"))
    ust.add_widget(ad_k)
    ust.add_widget(Cam("Menü", lambda: app.ana_menu(), size_hint_x=None, width=dp(76), boyut=13))
    ust.add_widget(Cam("Ayarlar", lambda: app.git("ayarlar"), size_hint_x=None, width=dp(84), boyut=13))
    kok.add_widget(ust)

    # ---------- tarih / hava seridi ----------
    serit = Panel(size_hint_y=None, height=dp(38), padding=[dp(10), 0])
    bilgi = etiket("", 13, LAV, "center")
    serit.add_widget(bilgi)
    kok.add_widget(serit)

    # ---------- orb ----------
    orb = Orb(size_hint_y=1)
    orb.komut = lambda: app.mikrofon()
    kok.add_widget(orb)

    # ---------- karsilama ----------
    bas_k = etiket("", 21, LAV, "center", dp(32))
    alt_k = etiket("Bugün senin için buradayım.", 14, SOLUK, "center", dp(24))
    kok.add_widget(bas_k)
    kok.add_widget(alt_k)

    # ---------- yardimcilar ----------
    def gm(metin):
        app.git("sohbet")

        def f(dt):
            app.girdi.text = metin
            app.gonder()
        Clock.schedule_once(f, 0.35)

    def sohbetten(fn):
        app.git("sohbet")
        Clock.schedule_once(lambda dt: fn(), 0.3)

    def ceviri():
        app.git("sohbet")

        def f(dt):
            app.girdi.text = "Şunu Türkçeye çevir: "
            app.girdi.focus = True
        Clock.schedule_once(f, 0.35)

    # ---------- gezinme sirasi ----------
    yuklu = set(app.modul_yuklu)
    nav = [("Notlar", lambda: app.git("notlar")),
           ("Hafıza", lambda: app.git("hafiza2" if "hafiza2" in yuklu else "hafiza"))]
    if "radar" in yuklu:
        nav.append(("Görevler", lambda: gm("radar")))
    if "proje" in yuklu:
        nav.append(("Projeler", lambda: gm("projeler")))
    if "sabah" in yuklu:
        nav.append(("Brifing", lambda: gm("günaydın")))
    if "odak" in yuklu:
        nav.append(("Odak", lambda: gm("odak 25")))
    if "ogren" in yuklu:
        nav.append(("Kelime", lambda: gm("kelime test")))
    if "komutlar" in yuklu:
        nav.append(("Komutlar", lambda: gm("komutlarım")))
    sv = ScrollView(size_hint_y=None, height=dp(44), do_scroll_y=False, bar_width=0)
    satir = BoxLayout(size_hint_x=None, spacing=dp(8))
    for ad, kom in nav:
        satir.add_widget(Cam(ad, kom, size_hint_x=None, width=dp(96), boyut=14))
    satir.width = len(nav) * dp(104)
    sv.add_widget(satir)
    kok.add_widget(sv)

    # ---------- hizli dugmeler ----------
    izgara = GridLayout(cols=3, spacing=dp(8), size_hint_y=None, height=dp(2 * 54 + 8))
    for ad, kom in [("Konuş", lambda: app.mikrofon()),
                    ("Sürekli", lambda: app.surekli_degistir()),
                    ("Foto", lambda: sohbetten(app.gorsel)),
                    ("Kamera", lambda: sohbetten(app.kamera)),
                    ("Kayıt", lambda: sohbetten(app.kayit_degistir)),
                    ("Çeviri", ceviri)]:
        izgara.add_widget(Cam(ad, kom, boyut=15))
    kok.add_widget(izgara)

    # ---------- mesaj cubugu ----------
    bar = Panel(size_hint_y=None, height=dp(52), radius=24, padding=dp(5), spacing=dp(6))
    girdi = TextInput(hint_text="Niko'ya bir şey söyle...", multiline=False,
                      background_normal="", background_active="", background_color=(0, 0, 0, 0),
                      foreground_color=YAZI, hint_text_color=SOLUK, cursor_color=YAZI,
                      padding=[dp(12), dp(13)])

    def yolla(*a):
        m = girdi.text.strip()
        if m:
            girdi.text = ""
            girdi.focus = False
            gm(m)
    girdi.bind(on_text_validate=yolla)
    bar.add_widget(girdi)
    bar.add_widget(Cam("Gönder", yolla, renk=(0.36, 0.25, 0.85, 0.9), radius=20,
                       size_hint_x=None, width=dp(82), boyut=14))
    kok.add_widget(bar)

    ekran.add_widget(kok)
    app.yonetici.add_widget(ekran)

    # ---------- karsilama / hava ----------
    def oku_sehir():
        try:
            with open(app.user_data_dir + "/sehir.txt", "r", encoding="utf-8") as f:
                return f.read().strip()
        except Exception:
            return ""

    def hava_is(sehir):
        m = ""
        try:
            r = requests.get("https://wttr.in/" + quote(sehir) + "?format=%C+%t&lang=tr", timeout=15)
            m = r.text.strip()[:60]
            if "<" in m or "Unknown" in m:
                m = ""
        except Exception:
            m = ""

        def bit(dt):
            if m:
                durum["hava_m"] = sehir.title() + ": " + m
                durum["hava_s"] = sehir
                durum["hava_t"] = time.time()
            yenile()
        Clock.schedule_once(bit, 0)

    def yenile(*a):
        n = datetime.datetime.now()
        h = n.hour
        selam = "İyi geceler" if (h < 5 or h >= 23) else "Günaydın" if h < 12 else "İyi günler" if h < 18 else "İyi akşamlar"
        try:
            ad = app.profil_oku().get("ad", "")
        except Exception:
            ad = ""
        bas_k.text = selam + (", " + ad if ad else "")
        tarih = "%s, %d %s" % (GUN[n.weekday()], n.day, AY[n.month - 1])
        sehir = oku_sehir()
        if not sehir:
            bilgi.text = tarih + "  |  Hava için yaz: şehir: Aşgabat"
        elif durum["hava_s"] == sehir and durum["hava_m"]:
            bilgi.text = tarih + "  |  " + durum["hava_m"]
        else:
            bilgi.text = tarih + "  |  Hava alınıyor..."
            if time.time() - durum["hava_t"] > 60:
                durum["hava_t"] = time.time()
                threading.Thread(target=hava_is, args=(sehir,), daemon=True).start()

    # ---------- animasyon dongusu ----------
    def guncelle(dt):
        orb.t += dt
        durum["say"] += 1
        if durum["say"] % 12 == 0:
            try:
                durum["konus"] = bool(app.sesli_acik() and app.tts.isSpeaking())
            except Exception:
                durum["konus"] = False
        simdi = time.time()
        if getattr(app, "kayit_acik", False) or simdi < durum["dinle"]:
            orb.durum = "dinle"
        elif durum["dusun"] and simdi - durum["dusun"] < 90:
            orb.durum = "dusun"
        elif durum["konus"]:
            orb.durum = "konus"
        else:
            orb.durum = "bekle"
        orb.ciz()

    def girildi(*a):
        yenile()
        if durum["olay"] is None:
            durum["olay"] = Clock.schedule_interval(guncelle, 1 / 24.0)

    def cikildi(*a):
        if durum["olay"] is not None:
            durum["olay"].cancel()
            durum["olay"] = None

    ekran.bind(on_enter=girildi, on_leave=cikildi)

    # ---------- mevcut fonksiyonlari sarmala ----------
    orig_sg = app.sohbet_goster

    def sg(bekleyen=None, hata=None):
        orig_sg(bekleyen=bekleyen, hata=hata)
        durum["dusun"] = time.time() if (bekleyen and not hata) else 0
    app.sohbet_goster = sg

    orig_mik = app.mikrofon

    def mik(*a):
        durum["dinle"] = time.time() + 12
        orig_mik()
    app.mikrofon = mik

    orig_gonder = app.gonder

    def gonder(*a):
        durum["dinle"] = 0
        try:
            if app.yonetici.current != "sohbet":
                app.git("sohbet")
        except Exception:
            pass
        orig_gonder(*a)
    app.gonder = gonder

    orig_git = app.git

    def git(adi):
        orig_git(adi)
        try:
            if adi == "orb":
                app.geri.height = 0
                app.geri.opacity = 0
            else:
                app.geri.height = dp(44)
                app.geri.opacity = 1
                for c in app.geri.children:
                    c.text = "← Ana sayfa"
                app.geri.komut = lambda: app.git("orb")
        except Exception:
            pass
    app.git = git

    def tus(pencere, key, *a):
        if key != 27:
            return False
        if app.yonetici.current == "orb":
            return False
        app.git("orb")
        return True
    try:
        Window.unbind(on_keyboard=app.tus)
    except Exception:
        pass
    Window.bind(on_keyboard=tus)

    app.modul_menu.insert(0, ("Ana sayfa", lambda: app.git("orb")))
    Clock.schedule_once(lambda dt: app.git("orb"), 0.9)
