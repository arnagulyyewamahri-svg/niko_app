import re
import datetime

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def kaydol(app, y):
    def ac(baslik, bas):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Events = autoclass("android.provider.CalendarContract$Events")
        bit = bas + datetime.timedelta(hours=1)
        b_ms = int(bas.timestamp() * 1000)
        e_ms = int(bit.timestamp() * 1000)
        it = Intent(Intent.ACTION_INSERT)
        it.setData(Events.CONTENT_URI)
        it.putExtra("title", baslik)
        try:
            it.putExtra("beginTime", b_ms)
            it.putExtra("endTime", e_ms)
        except Exception:
            Long = autoclass("java.lang.Long")
            it.putExtra("beginTime", Long(b_ms))
            it.putExtra("endTime", Long(e_ms))
        autoclass("org.kivy.android.PythonActivity").mActivity.startActivity(it)

    def komut(soru, kucuk):
        s = soru.strip()
        nk = s.translate(TR)
        if not nk.lower().startswith("takvim"):
            return False
        m = re.match(r"^takvim\s*:\s*(\d{1,2})\.(\d{1,2})(?:\.(\d{4}))?\s*(?:(\d{1,2})[:.](\d{2}))?\s*(.*)$",
                     nk, re.I | re.S)
        if not m:
            app.yerel_cevap(soru, "Şöyle yaz: takvim: 25.12 09:30 Uçuş Aşgabat İstanbul")
            return True
        ham = s.split(":", 1)[1].strip()
        baslik = re.sub(r"^\d{1,2}\.\d{1,2}(?:\.\d{4})?\s*(?:\d{1,2}[:.]\d{2})?\s*", "", ham).strip() or "Niko etkinliği"
        try:
            gun, ay = int(m.group(1)), int(m.group(2))
            bugun = datetime.date.today()
            yil = int(m.group(3)) if m.group(3) else bugun.year
            sa = int(m.group(4)) if m.group(4) else 9
            dk = int(m.group(5)) if m.group(5) else 0
            bas = datetime.datetime(yil, ay, gun, sa, dk)
            if not m.group(3) and bas.date() < bugun:
                bas = bas.replace(year=yil + 1)
            ac(baslik[:80], bas)
            app.yerel_cevap(soru, "Takvim açılıyor: %s, %s. Saati kontrol edip Kaydet'e bas." % (
                baslik[:40], bas.strftime("%d.%m.%Y %H:%M")))
        except Exception as e:
            app.yerel_cevap(soru, "Takvim açılamadı: " + str(e)[:120])
        return True

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Takvim", lambda: (app.git("sohbet"),
                           app.yerel_cevap("takvim", "Şöyle yaz: takvim: 25.12 09:30 Uçuş"))))
