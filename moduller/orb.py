import math
import time
import datetime
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle, PushMatrix, PopMatrix, Rotate
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.textinput import TextInput
from kivy.uix.widget import Widget

LAV = (0.92, 0.9, 1, 1)


class Panel(BoxLayout):
    def __init__(self, radius=14, **kw):
        super().__init__(**kw)
        self._r = dp(radius)
        with self.canvas.before:
            Color(0.09, 0.06, 0.18, 0.85)
            self._bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            Color(0.55, 0.42, 1, 0.5)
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
        cx, cy = self.center_x, self.center_y
        t, d = self.t, self.durum
        hiz = {"bekle": 0.5, "dinle": 1.4, "konus": 1.8}.get(d, 0.5)
        r = s * 0.30 * (1 + 0.03 * math.sin(t * (1.2 if d == "bekle" else 3.0)))
        with self.canvas:
            for i in range(7):
                rr = r * (1.8 - i * 0.12)
                Color(0.40, 0.30, 0.95, 0.035)
                Ellipse(pos=(cx - rr, cy - rr), size=(rr * 2, rr * 2))
            Color(0.02, 0.015, 0.07, 1)
            Ellipse(pos=(cx - r, cy - r), size=(2 * r, 2 * r))
            for i in range(6):
                rr = r * (0.95 - i * 0.13)
                Color(0.35, 0.22, 0.85, 0.10)
                Ellipse(pos=(cx - rr + r * 0.06, cy - rr - r * 0.06), size=(rr * 2, rr * 2))
            Color(1, 1, 1, 0.10)
            Ellipse(pos=(cx - r * 0.62, cy + r * 0.2), size=(r * 0.55, r * 0.3))
            Color(0.62, 0.5, 1, 0.9)
            Line(circle=(cx, cy, r), width=dp(1.1))
            k = r * (0.55 + 0.06 * math.sin(t * 2 * hiz + 1))
            Color(0.88, 0.82, 1, 1)
            Line(points=[cx, cy + k, cx, cy - k], width=dp(1.3))
            Line(points=[cx - k, cy, cx + k, cy], width=dp(1.3))
            Line(points=[cx - k * .4, cy - k * .4, cx + k * .4, cy + k * .4], width=dp(1))
            Line(points=[cx - k * .4, cy + k * .4, cx + k * .4, cy - k * .4], width=dp(1))
            if d == "dinle":
                for n in range(3):
                    ph = (t * 0.7 + n / 3.0) % 1.0
                    Color(0.7, 0.55, 1, 0.55 * (1 - ph))
                    Line(circle=(cx, cy, r * (1.05 + 0.85 * ph)), width=dp(1.2))
            elif d == "konus":
                pts = []
                for i in range(61):
                    ang = 2 * math.pi * i / 60
                    rr = r * 1.12 + r * 0.05 * math.sin(9 * ang + t * 6)
                    pts += [cx + rr * math.cos(ang), cy + rr * math.sin(ang)]
                Color(0.75, 0.6, 1, 0.85)
                Line(points=pts, width=dp(1.3))
            PushMatrix()
            Rotate(angle=-18, origin=(cx, cy))
            rw, rh = r * 2.9, r * 0.95
            Color(0.65, 0.52, 1, 0.9)
            Line(ellipse=(cx - rw / 2, cy - rh / 2, rw, rh), width=dp(1.2))
            bx = cx + rw / 2 * math.cos(t * hiz)
            by = cy + rh / 2 * math.sin(t * hiz)
            Color(0.7, 0.55, 1, 0.35)
            Ellipse(pos=(bx - dp(7), by - dp(7)), size=(dp(14), dp(14)))
            Color(1, 1, 1, 1)
            Ellipse(pos=(bx - dp(3), by - dp(3)), size=(dp(6), dp(6)))
            PopMatrix()


def kaydol(app, y):
    ekran = Screen(name="orb")
    kok = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))

    def zemin(*a):
        c = ekran.canvas.before
        c.clear()
        with c:
            Color(0.02, 0.012, 0.06, 1)
            Rectangle(pos=ekran.pos, size=ekran.size)
    ekran.bind(pos=zemin, size=zemin)

    ust = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    ust.add_widget(Label(text="Niko", font_size=sp(24), color=LAV, halign="left"))
    ust.add_widget(Dok("← Geri", lambda: app.git("ana"), size_hint_x=None, width=dp(90), boyut=13))
    kok.add_widget(ust)

    orb = Orb()
    kok.add_widget(orb)

    selam = Label(text="", font_size=sp(21), color=LAV, size_hint_y=None, height=dp(34))
    kok.add_widget(selam)
    kok.add_widget(Label(text="Bugün senin için buradayım.", font_size=sp(14),
                         color=(0.6, 0.58, 0.8, 1), size_hint_y=None, height=dp(24)))

    def sohbete(fn):
        app.git("sohbet")
        Clock.schedule_once(lambda dt: fn(), 0.3)

    sira = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    sira.add_widget(Dok("Sohbet", lambda: app.git("sohbet")))
    sira.add_widget(Dok("Notlar", lambda: app.git("notlar")))
    sira.add_widget(Dok("Hafıza", lambda: app.git("hafiza2" if "hafiza2" in app.modul_yuklu else "hafiza")))
    kok.add_widget(sira)

    sira2 = BoxLayout(size_hint_y=None, height=dp(48), spacing=dp(8))
    sira2.add_widget(Dok("Konuş", lambda: sohbete(app.mikrofon)))
    sira2.add_widget(Dok("Foto", lambda: sohbete(app.gorsel)))
    sira2.add_widget(Dok("Kamera", lambda: sohbete(app.kamera)))
    kok.add_widget(sira2)

    bar = Panel(size_hint_y=None, height=dp(50), radius=24, padding=dp(4), spacing=dp(6))
    girdi = TextInput(hint_text="Niko'ya bir şey söyle...", multiline=False, background_normal="",
                      background_active="", background_color=(0, 0, 0, 0), foreground_color=LAV,
                      hint_text_color=(0.6, 0.58, 0.8, 1), cursor_color=LAV, padding=[dp(12), dp(12)])

    def yolla(*a):
        m = girdi.text.strip()
        if not m:
            return
        girdi.text = ""
        girdi.focus = False
        app.git("sohbet")

        def f(dt):
            app.girdi.text = m
            app.gonder()
        Clock.schedule_once(f, 0.3)
    girdi.bind(on_text_validate=yolla)
    bar.add_widget(girdi)
    bar.add_widget(Dok("Gönder", yolla, size_hint_x=None, width=dp(80)))
    kok.add_widget(bar)

    ekran.add_widget(kok)
    app.yonetici.add_widget(ekran)
    orb.komut = lambda: sohbete(app.mikrofon)

    olay = {"o": None}

    def guncelle(dt):
        orb.t += dt
        try:
            konus = bool(app.sesli_acik() and app.tts.isSpeaking())
        except Exception:
            konus = False
        if getattr(app, "kayit_acik", False):
            orb.durum = "dinle"
        elif konus:
            orb.durum = "konus"
        else:
            orb.durum = "bekle"
        orb.ciz()

    def girildi(*a):
        h = datetime.datetime.now().hour
        s = "İyi geceler" if (h < 5 or h >= 23) else "Günaydın" if h < 12 else "İyi günler" if h < 18 else "İyi akşamlar"
        try:
            ad = app.profil_oku().get("ad", "")
        except Exception:
            ad = ""
        selam.text = s + (", " + ad if ad else "")
        if olay["o"] is None:
            olay["o"] = Clock.schedule_interval(guncelle, 1 / 20.0)

    def cikildi(*a):
        if olay["o"] is not None:
            olay["o"].cancel()
            olay["o"] = None

    ekran.bind(on_enter=girildi, on_leave=cikildi)
    app.modul_menu.append(("Orb (deneme)", lambda: app.git("orb")))
    Clock.schedule_once(lambda dt: app.git("orb"), 1.5)
