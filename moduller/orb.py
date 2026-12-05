import math
import time
import datetime
from kivy.clock import Clock
from kivy.graphics import (Color, Ellipse, Line, Rectangle, RoundedRectangle,
                           PushMatrix, PopMatrix, Rotate)
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

LAV = (0.93, 0.91, 1, 1)
SOL = (0.60, 0.56, 0.82, 1)


class Panel(BoxLayout):
    def __init__(self, radius=16, **kw):
        super().__init__(**kw)
        self._r = dp(radius)
        with self.canvas.before:
            Color(0.07, 0.05, 0.16, 0.9)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            Color(0.50, 0.38, 0.95, 0.55)
            self._ln = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=dp(1))
        self.bind(pos=self._g, size=self._g)

    def _g(self, *a):
        self._bg.pos = self.pos
        self._bg.size = self.size
        self._ln.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)


class Dok(ButtonBehavior, Panel):
    def __init__(self, yazi, komut, boyut=14, **kw):
        super().__init__(**kw)
        self.komut = komut
        self.add_widget(Label(text=yazi, font_size=sp(boyut), color=LAV))

    def on_release(self):
        self.komut()


class Nokta(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        with self.canvas:
            Color(0.55, 0.40, 1, 0.35)
            self.a = Ellipse()
            Color(0.80, 0.70, 1, 1)
            self.b = Ellipse()
        self.bind(pos=self.yer, size=self.yer)

    def yer(self, *x):
        s = min(self.width, self.height)
        cx, cy = self.center_x, self.center_y
        self.a.pos, self.a.size = (cx - s / 2, cy - s / 2), (s, s)
        self.b.pos, self.b.size = (cx - s * .22, cy - s * .22), (s * .44, s * .44)


class Orb(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.t = 0.0
        self.ph = 0.0
        self.durum = "bekle"
        self.komut = None
        with self.canvas:
            self.glow = []
            for i in range(5):
                c = Color(0.4, 0.3, 0.95, 0.04)
                self.glow.append((c, Ellipse()))
            Color(0.02, 0.015, 0.07, 1)
            self.govde = Ellipse()
            Color(0.35, 0.22, 0.85, 0.16)
            self.ic1 = Ellipse()
            Color(0.45, 0.30, 0.95, 0.12)
            self.ic2 = Ellipse()
            Color(1, 1, 1, 0.10)
            self.isik = Ellipse()
            Color(0.62, 0.50, 1, 0.9)
            self.kenar = Line(circle=(0, 0, 1), width=dp(1.1))
            self.yild_c = Color(0.9, 0.85, 1, 1)
            self.yd = Line(points=[0, 0, 0, 0], width=dp(1.3))
            self.yy = Line(points=[0, 0, 0, 0], width=dp(1.3))
            self.dinle_c = Color(0.7, 0.55, 1, 0)
            self.dinle = Line(circle=(0, 0, 1), width=dp(1.2))
            self.konus_c = Color(0.75, 0.6, 1, 0)
            self.konus = Line(points=[0, 0, 0, 0], width=dp(1.3))
            PushMatrix()
            self.rot = Rotate(angle=-18, origin=(0, 0))
            Color(0.65, 0.52, 1, 0.85)
            self.yorunge = Line(ellipse=(0, 0, 1, 1), width=dp(1.2))
            Color(0.7, 0.55, 1, 0.35)
            self.bh = Ellipse()
            Color(1, 1, 1, 1)
            self.bc = Ellipse()
            PopMatrix()
        self.bind(pos=self.yerles, size=self.yerles)

    def on_touch_down(self, touch):
        if self.collide_point(*touch.pos) and self.komut:
            self.komut()
            return True
        return super().on_touch_down(touch)

    def yerles(self, *a):
        s = min(self.width, self.height)
        if s <= 0:
            return
        cx, cy = self.center_x, self.center_y
        t, d = self.t, self.durum
        r = s * 0.30 * (1 + 0.03 * math.sin(t * (1.2 if d == "bekle" else 3.0)))
        for i, (c, e) in enumerate(self.glow):
            rr = r * (1.9 - i * 0.22)
            e.pos, e.size = (cx - rr, cy - rr), (rr * 2, rr * 2)
            c.a = 0.035 + 0.01 * math.sin(t + i)
        self.govde.pos, self.govde.size = (cx - r, cy - r), (2 * r, 2 * r)
        a1 = r * 0.85
        self.ic1.pos, self.ic1.size = (cx - a1 + r * .08, cy - a1 - r * .08), (a1 * 2, a1 * 2)
        a2 = r * 0.55
        self.ic2.pos, self.ic2.size = (cx - a2 + r * .1, cy - a2 - r * .1), (a2 * 2, a2 * 2)
        self.isik.pos, self.isik.size = (cx - r * .62, cy + r * .2), (r * .55, r * .3)
        self.kenar.circle = (cx, cy, r)
        k = r * (0.55 + 0.06 * math.sin(t * 2.2))
        self.yd.points = [cx, cy + k, cx, cy - k]
        self.yy.points = [cx - k, cy, cx + k, cy]
        if d == "dinle":
            p = (t * 0.7) % 1.0
            self.dinle_c.a = 0.55 * (1 - p)
            self.dinle.circle = (cx, cy, r * (1.05 + 0.85 * p))
        else:
            self.dinle_c.a = 0
        if d == "konus":
            self.konus_c.a = 0.85
            pts = []
            for i in range(41):
                ang = 2 * math.pi * i / 40
                rr = r * 1.12 + r * 0.05 * math.sin(9 * ang + t * 6)
                pts += [cx + rr * math.cos(ang), cy + rr * math.sin(ang)]
            self.konus.points = pts
        else:
            self.konus_c.a = 0
        self.rot.origin = (cx, cy)
        rw, rh = r * 2.9, r * 0.95
        self.yorunge.ellipse = (cx - rw / 2, cy - rh / 2, rw, rh)
        bx = cx + rw / 2 * math.cos(self.ph)
        by = cy + rh / 2 * math.sin(self.ph)
        self.bh.pos, self.bh.size = (bx - dp(7), by - dp(7)), (dp(14), dp(14))
        self.bc.pos, self.bc.size = (bx - dp(3), by - dp(3)), (dp(6), dp(6))

    def tick(self, dt):
        hiz = {"bekle": 0.5, "dinle": 1.4, "konus": 1.8}.get(self.durum, 0.5)
        self.t += dt
        self.ph += dt * hiz
        self.yerles()


def kaydol(app, y):
    ekran = Screen(name="ana")
    kok = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(10))

    def zemin(*a):
        c = ekran.canvas.before
        c.clear()
        with c:
            Color(0.02, 0.012, 0.06, 1)
            Rectangle(pos=ekran.pos, size=ekran.size)
    ekran.bind(pos=zemin, size=zemin)

    # ust
    ust = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(8))
    ust.add_widget(Widget(size_hint_x=1))
    ust.add_widget(Nokta(size_hint_x=None, width=dp(28)))
    ust.add_widget(Label(text="Niko", font_size=sp(26), color=LAV, size_hint_x=None, width=dp(80)))
    ust.add_widget(Widget(size_hint_x=1))
    kok.add_widget(ust)

    # orb
    orb = Orb()
    kok.add_widget(orb)

    # karsilama
    selam = Label(text="", font_size=sp(21), color=LAV, size_hint_y=None, height=dp(32))
    kok.add_widget(selam)
    kok.add_widget(Label(text="Bugün senin için buradayım.", font_size=sp(14),
                         color=SOL, size_hint_y=None, height=dp(22)))

    # menu
    def sohbete_yaz(metin):
        app.git("sohbet")

        def f(dt):
            app.girdi.text = metin
            app.gonder()
        Clock.schedule_once(f, 0.35)

    def hafiza():
        app.git("hafiza2" if "hafiza2" in app.modul_yuklu else "hafiza")

    def gorevler():
        if "radar" in app.modul_yuklu:
            sohbete_yaz("radar")
        else:
            app.git("notlar")

    def projeler():
        if "proje" in app.modul_yuklu:
            sohbete_yaz("projeler")
        else:
            app.git("notlar")

    menu = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    menu.add_widget(Dok("Hafıza", hafiza, boyut=13))
    menu.add_widget(Dok("Görevler", gorevler, boyut=13))
    menu.add_widget(Dok("Projeler", projeler, boyut=13))
    menu.add_widget(Dok("Ayarlar", lambda: app.git("ayarlar"), boyut=13))
    kok.add_widget(menu)

    # mesaj alani + mikrofon
    alt = BoxLayout(size_hint_y=None, height=dp(52), spacing=dp(8))
    alan = Dok("Niko'ya bir şey söyle...", lambda: app.sohbete_gir(), radius=26, boyut=14)
    for c in alan.children:
        c.color = SOL
    alt.add_widget(alan)
    alt.add_widget(Dok("Ses", lambda: (app.git("sohbet"), Clock.schedule_once(lambda dt: app.mikrofon(), 0.35)),
                       radius=26, size_hint_x=None, width=dp(70), boyut=14))
    kok.add_widget(alt)

    ekran.add_widget(kok)

    # eski ana ekrani bununla degistir
    yon = app.yonetici
    try:
        yon.remove_widget(yon.get_screen("ana"))
    except Exception:
        pass
    yon.add_widget(ekran)
    orb.komut = lambda: (app.git("sohbet"), Clock.schedule_once(lambda dt: app.mikrofon(), 0.35))

    durum = {"olay": None, "say": 0, "konus": False, "mik": 0}

    def guncelle(dt):
        durum["say"] += 1
        if durum["say"] % 10 == 0:
            try:
                durum["konus"] = bool(app.sesli_acik() and app.tts.isSpeaking())
            except Exception:
                durum["konus"] = False
        if getattr(app, "kayit_acik", False):
            orb.durum = "dinle"
        elif durum["konus"]:
            orb.durum = "konus"
        else:
            orb.durum = "bekle"
        orb.tick(dt)

    def girildi(*a):
        h = datetime.datetime.now().hour
        s = "İyi geceler" if (h < 5 or h >= 23) else "Günaydın" if h < 12 else "İyi günler" if h < 18 else "İyi akşamlar"
        try:
            ad = app.profil_oku().get("ad", "")
        except Exception:
            ad = ""
        selam.text = s + (", " + ad if ad else "")
        if durum["olay"] is None:
            durum["olay"] = Clock.schedule_interval(guncelle, 1 / 20.0)

    def cikildi(*a):
        if durum["olay"] is not None:
            durum["olay"].cancel()
            durum["olay"] = None

    ekran.bind(on_enter=girildi, on_leave=cikildi)
    Clock.schedule_once(lambda dt: setattr(yon, "current", "ana"), 0.3)
