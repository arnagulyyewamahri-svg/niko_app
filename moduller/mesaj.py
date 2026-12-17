import os
import re
import time
from urllib.parse import quote
from kivy.clock import Clock
from kivy.metrics import dp

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def kaydol(app, y):
    Dugme, MOR, BEYAZ = y["Dugme"], y["MOR"], y["BEYAZ"]
    durum = {"yol": os.path.join(app.user_data_dir, "mesaj_ses.m4a")}

    def act():
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def rehber_izni():
        from android.permissions import check_permission, request_permissions, Permission
        if check_permission(Permission.READ_CONTACTS):
            return True
        request_permissions([Permission.READ_CONTACTS])
        return False

    def sorgula(q):
        from jnius import autoclass
        Phone = autoclass("android.provider.ContactsContract$CommonDataKinds$Phone")
        cur = act().getContentResolver().query(
            Phone.CONTENT_URI, ["display_name", "data1"],
            "display_name LIKE ?", ["%" + q + "%"], "display_name ASC")
        sonuc, goruldu = [], set()
        if cur is None:
            return sonuc
        try:
            while cur.moveToNext():
                ad, no = cur.getString(0), cur.getString(1)
                tem = re.sub(r"\D", "", no or "")
                if ad and no and tem not in goruldu:
                    goruldu.add(tem)
                    sonuc.append((ad, no))
        finally:
            cur.close()
        return sonuc

    def bul(isim):
        q = re.split(r"['’]", isim.strip())[0].strip()
        while len(q) >= 3:
            s = sorgula(q)
            if s:
                return s
            q = q[:-1]
        return []

    def uluslararasi(no):
        t = re.sub(r"[^\d+]", "", no or "")
        if t.startswith("+"):
            return t[1:]
        if t.startswith("00"):
            return t[2:]
        return None

    # ---------- gonderme ----------
    def wa_yaz(no, metin):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        tel = uluslararasi(no)
        if tel:
            it = Intent(Intent.ACTION_VIEW, Uri.parse("https://wa.me/%s?text=%s" % (tel, quote(metin))))
            act().startActivity(it)
            return True
        it = Intent(Intent.ACTION_SEND)
        it.setType("text/plain")
        it.putExtra(Intent.EXTRA_TEXT, metin)
        it.setPackage("com.whatsapp")
        act().startActivity(it)
        return False

    def sms_yaz(no, metin):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        it = Intent(Intent.ACTION_SENDTO, Uri.parse("smsto:" + Uri.encode(no)))
        it.putExtra("sms_body", metin)
        act().startActivity(it)

    # ---------- sesten yaziya ----------
    def dikte_et(cb):
        from jnius import autoclass
        from android import activity
        Intent = autoclass("android.content.Intent")
        RI = autoclass("android.speech.RecognizerIntent")
        it = Intent(RI.ACTION_RECOGNIZE_SPEECH)
        it.putExtra(RI.EXTRA_LANGUAGE_MODEL, RI.LANGUAGE_MODEL_FREE_FORM)
        it.putExtra(RI.EXTRA_LANGUAGE, "tr-TR")
        it.putExtra(RI.EXTRA_PROMPT, "Mesajını söyle...")

        def sonuc(req, res, data):
            if req != 4545:
                return
            try:
                activity.unbind(on_activity_result=sonuc)
            except Exception:
                pass
            metin = None
            try:
                if res == -1 and data is not None:
                    l = data.getStringArrayListExtra(RI.EXTRA_RESULTS)
                    if l is not None and l.size() > 0:
                        metin = str(l.get(0))
            except Exception:
                metin = None
            Clock.schedule_once(lambda dt: cb(metin), 0)
        activity.bind(on_activity_result=sonuc)
        act().startActivityForResult(it, 4545)

    def metin_geldi(tur, ad, no, metin):
        if not metin:
            app.yerel_cevap("mesaj", "Söylediğini duyamadım. Tekrar dene: mesaj: " + ad)
            return
        try:
            if tur == "sms":
                sms_yaz(no, metin)
                app.yerel_cevap(ad + " SMS", "SMS ekranı açıldı: " + ad + "\n" + metin + "\nGönder'e sen bas.")
            else:
                direkt = wa_yaz(no, metin)
                ek = "" if direkt else "\nWhatsApp kişi seçme ekranı açıldı, " + ad + " kişisini seç."
                app.yerel_cevap(ad + " mesaj", "WhatsApp açıldı: " + ad + "\n" + metin + "\nGönder'e sen bas." + ek)
        except Exception as e:
            app.yerel_cevap("mesaj", "Mesaj uygulaması açılamadı: " + str(e)[:120])

    # ---------- sesli mesaj ----------
    def ses_uri():
        from jnius import autoclass
        CV = autoclass("android.content.ContentValues")
        JS = autoclass("java.lang.String")
        Audio = autoclass("android.provider.MediaStore$Audio$Media")
        Ver = autoclass("android.os.Build$VERSION")
        cr = act().getContentResolver()
        cv = CV()
        cv.put(JS("_display_name"), JS("niko_ses_%d.m4a" % int(time.time())))
        cv.put(JS("mime_type"), JS("audio/mp4"))
        if Ver.SDK_INT >= 29:
            cv.put(JS("relative_path"), JS("Music/Niko"))
        uri = cr.insert(Audio.EXTERNAL_CONTENT_URI, cv)
        if uri is None:
            raise Exception("ses dosyası oluşturulamadı")
        with open(durum["yol"], "rb") as f:
            veri = f.read()
        out = cr.openOutputStream(uri)
        out.write(bytearray(veri))
        out.flush()
        out.close()
        return uri

    def ses_paylas():
        from jnius import autoclass, cast
        Intent = autoclass("android.content.Intent")
        uri = ses_uri()
        it = Intent(Intent.ACTION_SEND)
        it.setType("audio/mp4")
        it.putExtra(Intent.EXTRA_STREAM, cast("android.os.Parcelable", uri))
        it.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
        it.setPackage("com.whatsapp")
        act().startActivity(it)

    def durdur(m):
        try:
            m.stop()
        except Exception:
            pass
        try:
            m.release()
        except Exception:
            pass

    def kayit_baslat(ad):
        from android.permissions import check_permission, request_permissions, Permission
        if not check_permission(Permission.RECORD_AUDIO):
            request_permissions([Permission.RECORD_AUDIO])
            app.yerel_cevap("sesli mesaj", "Mikrofon izni istendi. İzin verip komutu tekrar yaz.")
            return
        from jnius import autoclass
        from kivy.uix.popup import Popup
        from kivy.uix.boxlayout import BoxLayout
        from kivy.uix.label import Label
        MR = autoclass("android.media.MediaRecorder")
        m = MR()
        m.setAudioSource(1)
        m.setOutputFormat(2)
        m.setAudioEncoder(3)
        m.setAudioSamplingRate(44100)
        m.setAudioEncodingBitRate(96000)
        m.setOutputFile(durum["yol"])
        m.prepare()
        m.start()
        icerik = BoxLayout(orientation="vertical", spacing=dp(10), padding=dp(10))
        icerik.add_widget(Label(text=ad + " için kayıt yapılıyor.\nBitince aşağıya bas."))
        p = Popup(title="Sesli mesaj", content=icerik, size_hint=(0.9, 0.42), auto_dismiss=False)

        def bitir():
            p.dismiss()
            durdur(m)
            try:
                ses_paylas()
                app.yerel_cevap(ad + " sesli mesaj", "WhatsApp açıldı. " + ad + " kişisini seç ve Gönder'e bas.")
            except Exception as e:
                app.yerel_cevap("sesli mesaj", "Ses gönderilemedi: " + str(e)[:120])

        def iptal():
            p.dismiss()
            durdur(m)
        icerik.add_widget(Dugme("Bitir ve gönder", bitir, bg=MOR, renk=BEYAZ, size_hint_y=None, height=dp(52)))
        icerik.add_widget(Dugme("İptal", iptal, size_hint_y=None, height=dp(48)))
        p.open()

    # ---------- komut ----------
    def baslat(soru, tur, isim):
        try:
            if not rehber_izni():
                app.yerel_cevap(soru, "Rehber izni istendi. İzin verdikten sonra komutu tekrar yaz.")
                return
            kisi = bul(isim)
        except Exception as e:
            app.yerel_cevap(soru, "Rehber açılamadı: " + str(e)[:120])
            return
        if not kisi:
            app.yerel_cevap(soru, "Rehberde '" + isim + "' bulamadım.")
            return
        if len(kisi) > 1:
            app.yerel_cevap(soru, "Birden fazla kişi var, tam adını yaz:\n" +
                            "\n".join("%s: %s" % (a, n) for a, n in kisi[:6]))
            return
        ad, no = kisi[0]
        try:
            if tur == "sesli":
                app.yerel_cevap(soru, ad + " için sesli mesaj kaydı açılıyor.")
                Clock.schedule_once(lambda dt: kayit_baslat(ad), 0.4)
            else:
                app.yerel_cevap(soru, ad + " için dinliyorum. Telefon konuşma penceresini açacak, mesajını söyle.")
                Clock.schedule_once(lambda dt: dikte_et(lambda t: metin_geldi(tur, ad, no, t)), 0.4)
        except Exception as e:
            app.yerel_cevap(soru, "Başlatılamadı: " + str(e)[:120])

    def komut(soru, kucuk):
        s = soru.strip()
        m = re.match(r"^(sesli mesaj|yazili mesaj|mesaj|sms)\s*:\s*(.+)$", s.translate(TR), re.I)
        if not m:
            return False
        tur = {"sesli mesaj": "sesli", "yazili mesaj": "yazili", "mesaj": "yazili",
               "sms": "sms"}[m.group(1).lower()]
        baslat(soru, tur, s.split(":", 1)[1].strip())
        return True

    def hazir(soru, tur, isim, metin):
        try:
            if not rehber_izni():
                app.yerel_cevap(soru, "Rehber izni istendi. İzin verip isteğini tekrar söyle.")
                return
            kisi = bul(isim)
        except Exception as e:
            app.yerel_cevap(soru, "Rehber açılamadı: " + str(e)[:120])
            return
        if not kisi:
            app.yerel_cevap(soru, "Rehberde '" + isim + "' bulamadım.")
            return
        if len(kisi) > 1:
            app.yerel_cevap(soru, "Birden fazla kişi var, tam adını söyle:\n" +
                            "\n".join("%s: %s" % (a, n) for a, n in kisi[:6]))
            return
        ad, no = kisi[0]
        metin_geldi(tur, ad, no, metin)
    app.mesaj_hazir = hazir

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Mesaj gönder", lambda: (app.git("sohbet"), app.yerel_cevap(
        "mesaj", "Şöyle yaz:\nmesaj: Anne\nsesli mesaj: Anne\nsms: Anne"))))
