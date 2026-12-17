import threading

ARAC = [
    {"name": "mesaj_gonder",
     "description": "Rehberdeki birine mesaj hazirlar (WhatsApp ya da SMS). Kullanici 'anneye ... yaz' gibi bir sey soylerse kullan.",
     "parameters": {"type": "OBJECT", "properties": {
         "kisi": {"type": "STRING", "description": "rehberdeki kisinin adi, ek almadan (anneme degil anne)"},
         "metin": {"type": "STRING", "description": "gonderilecek mesajin kendisi"},
         "tur": {"type": "STRING", "description": "whatsapp ya da sms, belirtilmediyse whatsapp"}},
         "required": ["kisi", "metin"]}},
    {"name": "muzik_cal",
     "description": "Muzik uygulamasinda sarki ya da sanatci arar ve acar",
     "parameters": {"type": "OBJECT", "properties": {"sorgu": {"type": "STRING"}}, "required": ["sorgu"]}},
    {"name": "cevir",
     "description": "Bir metni baska bir dile cevirir ve sesli okur",
     "parameters": {"type": "OBJECT", "properties": {
         "dil": {"type": "STRING", "description": "Ingilizce, Rusca, Almanca, Ispanyolca, Fransizca, Arapca, Italyanca, Cince, Japonca, Korece, Turkce veya Turkmence"},
         "metin": {"type": "STRING"}},
         "required": ["dil", "metin"]}},
    {"name": "odak_baslat",
     "description": "Odaklanma zamanlayicisi baslatir",
     "parameters": {"type": "OBJECT", "properties": {"dakika": {"type": "INTEGER"}}, "required": ["dakika"]}},
    {"name": "yedekle",
     "description": "Kullanicinin notlarini, hafizasini ve gorevlerini yedekler",
     "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "hava_sor",
     "description": "Hava durumunu soyler. Sehir soylenmediyse bos birak, konumdan bulunur.",
     "parameters": {"type": "OBJECT", "properties": {"yer": {"type": "STRING"}}}},
    {"name": "rehber_ara",
     "description": "Rehberdeki birini aramak icin arama ekranini acar",
     "parameters": {"type": "OBJECT", "properties": {"kisi": {"type": "STRING"}}, "required": ["kisi"]}},
    {"name": "radar_goster",
     "description": "Kullanicinin yaklasan ve gecikmis gorevlerini gosterir",
     "parameters": {"type": "OBJECT", "properties": {}}},
    {"name": "brifing_ver",
     "description": "Gunluk ozet verir: tarih, hava, gorevler, notlar",
     "parameters": {"type": "OBJECT", "properties": {}}},
]
ISIM = set(a["name"] for a in ARAC)

TALIMAT = (" Kullanici bir is isterse ilgili araci kullan: mesaj yazmak ya da gondermek icin mesaj_gonder "
           "(kisiyi ve mesajin metnini kendin cikar), muzik icin muzik_cal, ceviri icin cevir, "
           "odaklanma icin odak_baslat, veri yedegi icin yedekle, hava icin hava_sor, "
           "rehberden birini aramak icin rehber_ara, gorevlerin durumu icin radar_goster, "
           "gunluk ozet icin brifing_ver. Sadece sohbet ediyorsa arac kullanma.")


def kaydol(app, y):
    try:
        import __main__
        __main__.ARACLAR[0]["function_declarations"].extend(ARAC)
    except Exception as e:
        raise Exception("araclar eklenemedi: " + str(e)[:80])

    def kom(komut):
        if app.modul_komut(komut, komut.lower()):
            return None
        return "Bu özellik yüklü değil ya da komut anlaşılmadı."

    def isle(ad, a, soru):
        if ad == "mesaj_gonder":
            if not hasattr(app, "mesaj_hazir"):
                return "Mesaj modülü yüklü değil."
            tur = "sms" if str(a.get("tur", "")).lower() == "sms" else "yazili"
            app.mesaj_hazir(soru, tur, str(a.get("kisi", "")), str(a.get("metin", "")))
            return None
        if ad == "muzik_cal":
            return kom("müzik: " + str(a.get("sorgu", "")))
        if ad == "cevir":
            return kom("çevir: %s: %s" % (a.get("dil", ""), a.get("metin", "")))
        if ad == "odak_baslat":
            dk = max(1, min(180, int(a.get("dakika", 25) or 25)))
            return kom("odak %d" % dk)
        if ad == "yedekle":
            return kom("yedekle")
        if ad == "hava_sor":
            yer = str(a.get("yer", "") or "").strip()
            if yer:
                app.sohbet_goster(bekleyen="hava " + yer)
                threading.Thread(target=app.hizli, args=(soru, "hava", yer), daemon=True).start()
                return None
            if app.modul_komut("hava", "hava"):
                return None
            return "Hangi şehrin havasını istiyorsun?"
        if ad == "rehber_ara":
            isim = str(a.get("kisi", ""))
            if app.modul_komut(isim + " ara", (isim + " ara").lower()):
                return None
            return "Rehberde '" + isim + "' bulamadım."
        if ad == "radar_goster":
            return kom("radar")
        if ad == "brifing_ver":
            return kom("günaydın")
        return "Bu işlemi bilmiyorum."

    orig = app.sonuc_isle

    def si(soru, cevap, hata):
        arac = getattr(app, "_arac", None)
        if arac and arac[0] in ISIM and cevap is not None:
            app._arac = None
            try:
                sonuc = isle(arac[0], arac[1], soru)
            except Exception as e:
                sonuc = "İşlem yapılamadı: " + str(e)[:100]
            if sonuc is None:
                return
            cevap = sonuc
        orig(soru, cevap, hata)

    app.sonuc_isle = si
    app.modul_talimat.append(lambda: TALIMAT)
