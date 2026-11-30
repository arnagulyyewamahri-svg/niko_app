import os
import re
import json
import threading

MODLAR = {"gece": "Gece", "sohbet": "Sohbet", "ders": "Ders", "görev": "Görev", "gorev": "Görev"}
HAZIR = {
    "gece moduna geç": "gece moduna geç; sesli aç; hız 0.8",
    "gündüz moduna geç": "sohbet moduna geç; sesli kapat; hız 1.0",
}


def kaydol(app, y):
    yol = os.path.join(app.user_data_dir, "komutlar.json")

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}

    def yaz(d):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)

    def adim(a, ek):
        a = a.strip()
        k = a.lower()
        m = re.match(r"^(?:alarm|hatırlat|hatirlat)\s*(\d{1,2})[:.](\d{2})\s*(.*)$", k)
        if m:
            sonuc = app.alarm_kur(int(m.group(1)), int(m.group(2)), m.group(3).strip() or "Niko hatırlatıcı")
            return sonuc
        if k.startswith("not al:"):
            s = app.notlari_oku()
            s.append(a.split(":", 1)[1].strip())
            app.notlari_yaz(s)
            return "Not kaydedildi"
        m = re.match(r"^hatırla\s*(kişi|hedef|proje|tercih|görev|karar)?\s*:\s*(.+)$", a, re.I)
        if m:
            import datetime
            p = os.path.join(app.user_data_dir, "bilgi.json")
            try:
                with open(p, "r", encoding="utf-8") as f:
                    l = json.load(f)
            except Exception:
                l = []
            l.append({"t": (m.group(1) or "bilgi").lower(), "m": m.group(2).strip()[:300],
                      "z": datetime.datetime.now().strftime("%d.%m.%Y")})
            with open(p, "w", encoding="utf-8") as f:
                json.dump(l[-300:], f, ensure_ascii=False)
            return "Hafızaya eklendi"
        m = re.match(r"^(\S+)\s+moduna\s+geç$", k)
        if m:
            ad = MODLAR.get(m.group(1))
            if not ad:
                raise Exception("bilinmeyen mod: " + m.group(1))
            app.mod = ad
            for c in app.mod_dugme.children:
                c.text = ad
            return "Mod: " + ad
        if k in ("sesli aç", "sesli ac", "sesli kapat"):
            ac = k != "sesli kapat"
            with open(app.sesli_dosyasi(), "w") as f:
                f.write("1" if ac else "0")
            return "Sesli cevap " + ("açık" if ac else "kapalı")
        m = re.match(r"^hız\s*(\d+(?:[.,]\d+)?)$", k)
        if m:
            h = float(m.group(1).replace(",", "."))
            if not 0.5 <= h <= 2.0:
                raise Exception("hız 0.5 ile 2.0 arasında olmalı")
            app.hiz = h
            try:
                app.tts.setSpeechRate(h)
            except Exception:
                pass
            try:
                app._yaz(app.hiz_d, "Hız " + str(h))
            except Exception:
                pass
            return "Hız " + str(h)
        m = re.match(r"^hava\s+(.+)$", k)
        if m:
            ek.append(("hava", a.split(None, 1)[1].strip()))
            return "Hava sorgusu başlatıldı"
        if k.endswith(" aç") or k.endswith(" ac"):
            return app.uygulama_ac(k[:-3].strip())
        raise Exception("anlaşılmayan adım")

    def calistir(soru, ad, adimlar):
        satir = []
        ek = []
        for a in [x for x in adimlar.split(";") if x.strip()]:
            try:
                satir.append("Tamam: " + str(adim(a, ek)))
            except Exception as e:
                satir.append("Hata (" + a.strip()[:25] + "): " + str(e)[:80])
        app.yerel_cevap(soru, ad + " çalıştı:\n" + "\n".join(satir))
        for tur, arg in ek:
            app.sohbet_goster(bekleyen="hava " + arg)
            threading.Thread(target=app.hizli, args=("hava " + arg, "hava", arg), daemon=True).start()

    def liste():
        d = dict(HAZIR)
        d.update(oku())
        return "\n".join("%s = %s" % (a, b) for a, b in d.items())

    def komut(soru, kucuk):
        k = kucuk.strip().rstrip(".!")
        s = soru.strip()
        m = re.match(r"^komut\s+tan[ıi]mla\s*:\s*(.+?)\s*=\s*(.+)$", s, re.I | re.S)
        if m:
            ad = m.group(1).strip().lower()[:30]
            if ad in HAZIR or not ad:
                app.yerel_cevap(soru, "Bu isim hazır komuta ait, başka bir isim seç.")
                return True
            d = oku()
            d[ad] = m.group(2).strip()
            yaz(d)
            app.yerel_cevap(soru, "Komut kaydedildi. Çalıştırmak için sadece '" + ad + "' yaz.")
            return True
        m = re.match(r"^komut\s+sil\s*:\s*(.+)$", k)
        if m:
            d = oku()
            if d.pop(m.group(1).strip(), None) is None:
                app.yerel_cevap(soru, "Böyle bir komutun yok. 'komutlarım' yazıp bak.")
            else:
                yaz(d)
                app.yerel_cevap(soru, "Komut silindi.")
            return True
        if k in ("komutlarım", "komutlarim"):
            app.yerel_cevap(soru, liste())
            return True
        d = dict(HAZIR)
        d.update(oku())
        if k in d:
            calistir(soru, k, d[k])
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Komutlarım", lambda: (app.git("sohbet"), app.yerel_cevap("komutlarım", liste()))))
