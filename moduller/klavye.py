from kivy.clock import Clock


def kaydol(app, y):
    def uygula(dt):
        for ad in ("girdi", "not_girdi", "pr_ad", "pr_hk"):
            w = getattr(app, ad, None)
            if w is None:
                continue
            try:
                w.input_type = "text"
                w.keyboard_suggestions = True
            except Exception:
                pass
    Clock.schedule_once(uygula, 0.5)
