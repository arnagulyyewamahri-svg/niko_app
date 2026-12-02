import os
import json
import datetime
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView

ISIM = ("gorev_ekle", "takvim_ekle", "hatirla")

ARAC = [
    {"name": "gorev_ekle",
     "description": "Kullanicinin yapilacaklar listesine gorev ekler (ornek: bilet al, rapor teslim et)",
     "parameters": {"type": "OBJECT", "properties": {
         "metin": {"type": "STRING", "description": "gorevin kisa aciklamasi"},
         "tarih": {"type": "STRING", "description": "varsa GG.AA formatinda tarih, ornek 25.12"}},
         "required": ["metin"]}},
    {"name": "takvim_ekle",
     "description": "Saatli etkinligi (ucus, randevu, toplanti) telefonun takvimine ekler",
     "parameters": {"type": "OBJECT", "properties": {
         "baslik": {"type": "STRING"},
         "gun": {"type": "INTEGER"}, "ay": {"type": "INTEGER"},
         "saat": {"type": "INTEGER", "description": "0-23, bilinmiyorsa 9"},
         "dakika": {"type": "INTEGER"}},
         "required": ["baslik", "gun", "ay"]}},
    {"name": "hatirla",
     "description": "Kullanici hakkinda kalici bilgi kaydeder (kisi, hedef, tercih, karar)",
     "parameters": {"type": "OBJECT", "properties": {
         "kategori": {"type": "STRING", "description": "bilgi, kisi, hedef, proje, tercih veya karar"},
         "metin": {"type": "STRING"}},
         "required": ["metin"]}},
]

TALIMAT = (" Kullanici saatli bir etkinlik soylerse takvim_ekle, tarihli ya da tarihsiz yapilacak bir is "
           "soylerse gorev_ekle, kendisi hakkinda kalici bir bilgi soylerse hatirla aracini kullan.")


def kaydol(app, y):
    Dugme, KART2 = y["Dugme"], y["KART2"]
    bilgi_yol = os.path.join(app.user_data_dir, "bilgi.json")

    def bilgi_ekle(kat, metin):
        try:
            with open(bilgi_yol, "r", encoding="utf-8") as f:
                l = json.load(f)
        except Exception:
            l = []
        l.append({"t": kat, "m": metin.strip()[:300],
                  "z": datetime.datetime.now().strftime("%d.%m.%Y")})
        with open(bilgi_yol, "w", encoding="utf-8") as f:
            json.dump(l[-300:], f, ensure_ascii=False)

    def takvim_ac(baslik, bas):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Events = autoclass("android.provider.CalendarContract$Events")
        it = Intent(Intent.ACTION_INSERT)
        it.setData(Events.CONTENT_URI)
        it.putExtra("title", baslik)
        it.putExtra("beginTime", int(bas.timestamp() * 1000))
        it.putExtra("endTime", int((bas + datetime.timedelta(hours=1)).timestamp() * 1000))
        autoclass("org.kivy.android.PythonActivity").mActivity.startActivity(it)

    def isle(ad, a):
        if ad == "gorev_ekle":
            metin = str(a.get("metin", "")).strip()
            tarih = str(a.get("tarih", "") or "").strip()
            if tarih and tarih not in metin:
                metin += " " + tarih
            if not metin:
                return "Görev metni boş geldi."
            bilgi_ekle("görev", metin)
            return "Görev eklendi: " + metin
        if ad == "hatirla":
            kat = str(a.get("kategori", "bilgi")).lower()
            kat = {"kisi": "kişi"}.get(kat, kat)
            if kat not in ("bilgi", "kişi", "hedef", "proje", "tercih", "karar", "görev"):
                kat = "bilgi"
            bilgi_ekle(kat, str(a.get("metin", "")))
            return "Kaydettim (" + kat + ")."
        if ad == "takvim_ekle":
            n = datetime.datetime.now()
            gun, ay = int(a.get("gun")), int(a.get("ay"))
            sa = int(a.get("saat", 9) or 9)
            dk = int(a.get("dakika", 0) or 0)
            bas = datetime.datetime(n.year, ay, gun, sa, dk)
            if bas.date() < n.date():
                bas = bas.replace(year=n.year + 1)
            baslik = str(a.get("baslik", "Niko etkinliği"))[:80]
            takvim_ac(baslik, bas)
            return "Takvim açılıyor: %s, %s. Kaydet'e bas." % (baslik, bas.strftime("%d.%m.%Y %H:%M"))
        return "Bu işlemi bilmiyorum."

    # --- Gemini araclarina ekle ---
    try:
        import __main__
        __main__.ARACLAR[0]["function_declarations"].extend(ARAC)
    except Exception as e:
        raise Exception("araclar eklenemedi: " + str(e)[:80])

    orig = app.sonuc_isle

    def si(soru, cevap, hata):
        arac = getattr(app, "_arac", None)
        if arac and arac[0] in ISIM and cevap is not None:
            app._arac = None
            try:
                cevap = isle(arac[0], arac[1])
            except Exception as e:
                cevap = "İşlem yapılamadı: " + str(e)[:100]
        orig(soru, cevap, hata)

    app.sonuc_isle = si
    app.modul_talimat.append(lambda: TALIMAT)

    # --- ana ekran dugme satiri ---
    def yaz_gonder(metin, hemen):
        app.git("sohbet")

        def f(dt):
            app.girdi.text = metin
            if hemen:
                app.gonder()
            else:
                app.girdi.focus = True
        Clock.schedule_once(f, 0.3)

    try:
        grid = None
        for w in app.yonetici.get_screen("ana").walk():
            if isinstance(w, GridLayout) and w.cols == 2:
                grid = w
                break
        if grid is not None:
            sv = ScrollView(size_hint_y=None, height=dp(48), do_scroll_y=False, bar_width=0)
            satir = BoxLayout(size_hint_x=None, spacing=dp(8))
            satir.bind(minimum_width=satir.setter("width"))
            for ad, kom, hemen in [("Görev", "görev: ", False), ("Radar", "radar", True),
                                   ("Brifing", "günaydın", True), ("Odak", "odak 25", True),
                                   ("Kelime", "kelime test", True), ("Takvim", "takvim: ", False)]:
                satir.add_widget(Dugme(ad, lambda k=kom, h=hemen: yaz_gonder(k, h), bg=KART2,
                                       size_hint_x=None, width=dp(100), boyut=14))
            satir.width = dp(108) * 6
            sv.add_widget(satir)
            ust = grid.parent
            ust.add_widget(sv, index=ust.children.index(grid))
    except Exception:
        pass
