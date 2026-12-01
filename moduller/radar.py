import os
import re
import json
import datetime
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.uix.gridlayout import GridLayout

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def tarih_bul(metin):
    bugun = datetime.date.today()
    k = metin.translate(TR).lower()
    m = re.search(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?", k)
    if m:
        try:
            yil = int(m.group(3)) if m.group(3) else bugun.year
            return datetime.date(yil, int(m.group(2)), int(m.group(1)))
        except Exception:
            return None
    if "yarin" in k:
        return bugun + datetime.timedelta(days=1)
    if "bugun" in k:
        return bugun
    return None


def kaydol(app, y):
    etiket, Kart, KART, SOLUK, YAZI = y["etiket"], y["Kart"], y["KART"], y["SOLUK"], y["YAZI"]
    yol = os.path.join(app.user_data_dir, "bilgi.json")

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def tara():
        bugun = datetime.date.today()
        gec, bug, yar, hafta, tarihsiz = [], [], [], [], []
        for x in oku():
            if x.get("t") != "görev":
                continue
            t = tarih_bul(x["m"])
            if t is None:
                tarihsiz.append(x["m"])
                continue
            fark = (t - bugun).days
            if fark < 0:
                gec.append((fark, x["m"]))
            elif fark == 0:
                bug.append(x["m"])
            elif fark == 1:
                yar.append(x["m"])
            elif fark <= 30:
                hafta.append((fark, x["m"]))
        return gec, bug, yar, hafta, tarihsiz

    def ozet():
        gec, bug, yar, hafta, tarihsiz = tara()
        p = []
        if gec:
            p.append("%d gecikmiş" % len(gec))
        if bug:
            p.append("%d bugün" % len(bug))
        if yar:
            p.append("%d yarın" % len(yar))
        if hafta:
            p.append("%d yaklaşan" % len(hafta))
        if tarihsiz:
            p.append("%d tarihsiz" % len(tarihsiz))
        return "Radar: " + (", ".join(p) if p else "temiz")

    def detay():
        gec, bug, yar, hafta, tarihsiz = tara()
        s = []
        if gec:
            s.append("Gecikmiş:\n" + "\n".join("- %s (%d gün)" % (m, -f) for f, m in gec))
        if bug:
            s.append("Bugün:\n" + "\n".join("- " + m for m in bug))
        if yar:
            s.append("Yarın:\n" + "\n".join("- " + m for m in yar))
        if hafta:
            s.append("Yaklaşan:\n" + "\n".join("- %s (%d gün sonra)" % (m, f) for f, m in sorted(hafta)))
        if tarihsiz:
            s.append("Tarihsiz:\n" + "\n".join("- " + m for m in tarihsiz[-5:]))
        return "\n\n".join(s) if s else "Radar temiz. Tarihli görev eklemek için: görev: Rapor teslim 15.12"

    # ---- ana ekran karti ----
    et = None
    try:
        ana = app.yonetici.get_screen("ana")
        grid = None
        for w in ana.walk():
            if isinstance(w, GridLayout) and w.cols == 2:
                grid = w
                break
        if grid is not None:
            kart = Kart(bg=KART, padding=dp(10), size_hint_y=None, height=dp(44))
            et = etiket("", 13, SOLUK, "left")
            kart.add_widget(et)
            ust = grid.parent
            ust.add_widget(kart, index=ust.children.index(grid) + 1)
    except Exception:
        et = None

    def yenile(*a):
        if et is not None:
            et.text = ozet()

    try:
        app.yonetici.get_screen("ana").bind(on_pre_enter=yenile)
    except Exception:
        pass
    Clock.schedule_once(yenile, 2)

    def komut(soru, kucuk):
        s = soru.strip()
        k = kucuk.translate(TR).strip().rstrip(".!")
        m = re.match(r"^gorev\s*:\s*(.+)$", s.translate(TR), re.I | re.S)
        if m:
            metin = s.split(":", 1)[1].strip()[:300]
            l = oku()
            l.append({"t": "görev", "m": metin, "z": datetime.date.today().strftime("%d.%m.%Y")})
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(l[-300:], f, ensure_ascii=False)
            yenile()
            app.yerel_cevap(soru, "Görev eklendi. " + ozet())
            return True
        if k in ("radar", "yaklasan isler", "yaklasanlar", "gorevlerim"):
            app.yerel_cevap(soru, detay())
            return True
        m = re.match(r"^bitti\s*:\s*(.+)$", k)
        if m:
            aranan = m.group(1).strip()
            l = oku()
            for i in range(len(l) - 1, -1, -1):
                if l[i].get("t") == "görev" and aranan in l[i]["m"].translate(TR).lower():
                    sil = l.pop(i)
                    with open(yol, "w", encoding="utf-8") as f:
                        json.dump(l, f, ensure_ascii=False)
                    yenile()
                    app.yerel_cevap(soru, "Tamamlandı: " + sil["m"])
                    return True
            app.yerel_cevap(soru, "Bu kelimeyle görev bulamadım. 'radar' yazıp bak.")
            return True
        return False

    def talimat():
        gec, bug, yar, hafta, tarihsiz = tara()
        if not (gec or bug or yar):
            return ""
        return " Kullanicinin yaklasan gorevleri: gecikmis %d, bugun %d, yarin %d." % (len(gec), len(bug), len(yar))

    app.modul_komutlar.append(komut)
    app.modul_talimat.append(talimat)
    app.modul_menu.append(("Radar", lambda: (app.git("sohbet"), app.yerel_cevap("radar", detay()))))
