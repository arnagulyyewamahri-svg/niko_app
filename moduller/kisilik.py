import re

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")

RUH = (" Kullanicinin mesajinin tonunu anla ve ona gore cevap ver: uzgun ya da stresliyse sakin ve destekleyici ol, "
       "acelesi varsa cok kisa ve net ol, bir sey ogrenmek istiyorsa adim adim ogretici ol, sakin sohbetteyse samimi ol. "
       "Tonu analiz ettigini asla belirtme.")
FISILTI = " Fisilti modundasin: en fazla iki kisa cumle ile, cok sakin ve yumusak cevap ver."


def kaydol(app, y):
    durum = {"ruh": True, "fisilti": False}

    def tts(fn, v):
        try:
            getattr(app.tts, fn)(float(v))
        except Exception:
            pass

    def mod_yaz(ad):
        app.mod = ad
        try:
            for c in app.mod_dugme.children:
                c.text = ad
        except Exception:
            pass

    def talimat():
        s = RUH if durum["ruh"] else ""
        if durum["fisilti"]:
            s += FISILTI
        return s

    def komut(soru, kucuk):
        nk = soru.translate(TR).lower().strip().rstrip(".!")
        if nk in ("fisilti", "fisilti modu", "fisilti ac", "fisilti modunu ac"):
            durum["fisilti"] = True
            mod_yaz("Gece")
            tts("setSpeechRate", 0.85)
            tts("setPitch", 0.8)
            app.yerel_cevap(soru, "Fısıltı modu açık. Kapatmak için: fısıltı kapat")
            return True
        if nk in ("fisilti kapat", "fisilti bitir"):
            durum["fisilti"] = False
            mod_yaz("Sohbet")
            tts("setSpeechRate", getattr(app, "hiz", 1.0))
            tts("setPitch", 1.0)
            app.yerel_cevap(soru, "Fısıltı modu kapandı.")
            return True
        if nk in ("ruh hali kapat", "ruh hali ac"):
            durum["ruh"] = nk.endswith("ac")
            app.yerel_cevap(soru, "Ruh hâline göre konuşma " + ("açık." if durum["ruh"] else "kapalı."))
            return True
        m = re.match(r"^ses (kalin|ince|normal)$", nk)
        if m:
            p = {"kalin": 0.7, "ince": 1.4, "normal": 1.0}[m.group(1)]
            tts("setPitch", p)
            app.yerel_cevap(soru, "Ses tonu ayarlandı. 'Sesli cevap' açıksa bir sonraki cevapta duyarsın.")
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_talimat.append(talimat)
    app.modul_menu.append(("Fısıltı modu", lambda: (app.git("sohbet"), komut("fısıltı", "fısıltı"))))
