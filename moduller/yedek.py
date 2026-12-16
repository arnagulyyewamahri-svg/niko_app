import os
import re
import json
import datetime
from kivy.clock import Clock

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
IZINLI = ["hafiza.json", "notlar.txt", "bilgi.json", "projeler.json", "kelime.json",
          "komutlar.json", "profil.json", "ayarlar2.json", "sehir.txt", "sesli.txt",
          "tema.txt", "muzik.txt", "yazi_boyut.txt"]


def kaydol(app, y):
    d = app.user_data_dir

    def act():
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def yedekle():
        dosyalar = {}
        for n in IZINLI:
            p = os.path.join(d, n)
            if os.path.exists(p):
                with open(p, "r", encoding="utf-8", errors="ignore") as f:
                    dosyalar[n] = f.read()
        if not dosyalar:
            return "Yedeklenecek bir şey bulamadım."
        simdi = datetime.datetime.now()
        icerik = json.dumps({"surum": 1, "tarih": simdi.strftime("%d.%m.%Y %H:%M"),
                             "dosyalar": dosyalar}, ensure_ascii=False)
        ad = "niko_yedek_%s.json" % simdi.strftime("%Y%m%d_%H%M")
        from jnius import autoclass
        CV = autoclass("android.content.ContentValues")
        JS = autoclass("java.lang.String")
        Dl = autoclass("android.provider.MediaStore$Downloads")
        cr = act().getContentResolver()
        cv = CV()
        cv.put(JS("_display_name"), JS(ad))
        cv.put(JS("mime_type"), JS("application/json"))
        cv.put(JS("relative_path"), JS("Download/Niko"))
        uri = cr.insert(Dl.EXTERNAL_CONTENT_URI, cv)
        if uri is None:
            raise Exception("yedek dosyası oluşturulamadı")
        out = cr.openOutputStream(uri)
        out.write(bytearray(icerik.encode("utf-8")))
        out.flush()
        out.close()
        return "Yedek kaydedildi: İndirilenler/Niko/%s (%d dosya). API anahtarı yedeğe girmez." % (ad, len(dosyalar))

    def geri_sec():
        from jnius import autoclass
        from android import activity
        Intent = autoclass("android.content.Intent")
        it = Intent(Intent.ACTION_GET_CONTENT)
        it.setType("*/*")
        it.addCategory(Intent.CATEGORY_OPENABLE)

        def sonuc(req, res, data):
            if req != 4646:
                return
            try:
                activity.unbind(on_activity_result=sonuc)
            except Exception:
                pass
            Clock.schedule_once(lambda dt: geri_oku(res, data), 0)
        activity.bind(on_activity_result=sonuc)
        act().startActivityForResult(it, 4646)

    def geri_oku(res, data):
        if res != -1 or data is None:
            app.yerel_cevap("geri yükle", "Dosya seçilmedi.")
            return
        try:
            from jnius import autoclass
            Scanner = autoclass("java.util.Scanner")
            ins = act().getContentResolver().openInputStream(data.getData())
            sc = Scanner(ins, "UTF-8").useDelimiter("\\A")
            metin = str(sc.next()) if sc.hasNext() else ""
            ins.close()
            veri = json.loads(metin)
            dosyalar = veri["dosyalar"]
            if not isinstance(dosyalar, dict):
                raise ValueError("yedek biçimi bozuk")
            sayi = 0
            for n, icerik in dosyalar.items():
                if n in IZINLI and isinstance(icerik, str):
                    with open(os.path.join(d, n), "w", encoding="utf-8") as f:
                        f.write(icerik)
                    sayi += 1
            if sayi == 0:
                raise ValueError("içinde Niko verisi yok")
            app.gecmis = app.yukle()
            app.yerel_cevap("geri yükle", "Yedek geri yüklendi (%d dosya, tarih: %s). Tüm ayarların görünmesi için uygulamayı kapatıp aç." % (
                sayi, veri.get("tarih", "?")))
        except Exception as e:
            app.yerel_cevap("geri yükle", "Geri yüklenemedi: " + str(e)[:120] + "\nMevcut verilerine dokunulmadı.")

    def komut(soru, kucuk):
        nk = soru.translate(TR).lower().strip().rstrip(".!")
        if nk in ("yedekle", "yedek al", "yedek"):
            try:
                app.yerel_cevap(soru, yedekle())
            except Exception as e:
                app.yerel_cevap(soru, "Yedeklenemedi: " + str(e)[:120])
            return True
        if nk in ("geri yukle", "yedekten geri yukle", "yedegi geri yukle"):
            try:
                app.yerel_cevap(soru, "Dosya seçme ekranı açılıyor. İndirilenler/Niko klasöründeki yedeği seç.")
                Clock.schedule_once(lambda dt: geri_sec(), 0.4)
            except Exception as e:
                app.yerel_cevap(soru, "Açılamadı: " + str(e)[:120])
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Yedekle", lambda: (app.git("sohbet"), komut("yedekle", "yedekle"))))
    app.modul_menu.append(("Geri yükle", lambda: (app.git("sohbet"), komut("geri yükle", "geri yükle"))))
