import math
from kivy.clock import Clock
from kivy.graphics import Color, Ellipse, Line, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget

LAV = (0.93, 0.91, 1, 1)


class Orb(Widget):
    def __init__(self, **kw):
        super().__init__(**kw)
        self.t = 0.0
        with self.canvas:
            self.cg = [Color(0.4, 0.3, 0.95, 0.05) for _ in range(4)]
            self.eg = [Ellipse() for _ in range(4)]
            Color(0.02, 0.015, 0.07, 1)
            self.govde = Ellipse()
            Color(0.35, 0.22, 0.85, 0.18)
            self.ic = Ellipse()
            Color(0.62, 0.5, 1, 0.9)
            self.kenar = Line(circle=(0, 0, 1), width=dp(1.2))
            Color(0.9, 0.85, 1, 1)
            self.d1 = Line(points=[0, 0, 0, 0], width=dp(1.3))
            self.d2 = Line(points=[0, 0, 0, 0], width=dp(1.3))
            Color(0.65, 0.52, 1, 0.8)
            self.halka = Line(circle=(0, 0, 1), width=dp(1.1))
        self.bind(pos=self.ciz, size=self.ciz)

    def ciz(self, *a):
        s = min(self.width, self.height)
        if s <= 0:
            return
        cx, cy = self.center_x, self.center_y
        r = s * 0.30 * (1 + 0.03 * math.sin(self.t * 1.3))
        for i, e in enumerate(self.eg):
            rr = r * (1.8 - i * 0.2)
            e.pos, e.size = (cx - rr, cy - rr), (rr * 2, rr * 2)
        self.govde.pos, self.govde.size = (cx - r, cy - r), (2 * r, 2 * r)
        a1 = r * 0.7
        self.ic.pos, self.ic.size = (cx - a1 + r * .1, cy - a1 - r * .1), (a1 * 2, a1 * 2)
        self.kenar.circle = (cx, cy, r)
        k = r * (0.55 + 0.06 * math.sin(self.t * 2))
        self.d1.points = [cx, cy + k, cx, cy - k]
        self.d2.points = [cx - k, cy, cx + k, cy]
        self.halka.circle = (cx, cy, r * (1.15 + 0.1 * math.sin(self.t)))

    def tick(self, dt):
        self.t += dt
        self.ciz()


def kaydol(app, y):
    ekran = Screen(name="orb")
    kok = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

    def zemin(*a):
        ekran.canvas.before.clear()
        with ekran.canvas.before:
            Color(0.02, 0.012, 0.06, 1)
            Rectangle(pos=ekran.pos, size=ekran.size)
    ekran.bind(pos=zemin, size=zemin)

    kok.add_widget(Label(text="Niko", font_size=sp(26), color=LAV, size_hint_y=None, height=dp(44)))
    orb = Orb()
    kok.add_widget(orb)
    kok.add_widget(Label(text="Bugün senin için buradayım.", font_size=sp(16),
                         color=LAV, size_hint_y=None, height=dp(30)))
    kok.add_widget(y["Dugme"]("← Geri", lambda: app.git("ana"), bg=y["KART"],
                              size_hint_y=None, height=dp(48)))
    ekran.add_widget(kok)
    app.yonetici.add_widget(ekran)

    olay = {"o": None}

    def gir(*a):
        if olay["o"] is None:
            olay["o"] = Clock.schedule_interval(orb.tick, 1 / 15.0)

    def cik(*a):
        if olay["o"] is not None:
            olay["o"].cancel()
            olay["o"] = None
    ekran.bind(on_enter=gir, on_leave=cik)
    app.modul_menu.append(("Orb (deneme)", lambda: app.git("orb")))
