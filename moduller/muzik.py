import os
import re
from urllib.parse import quote
from kivy.clock import Clock

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
UYGULAMA = {
    "spotify": ("Spotify", "com.spotify.music"),
    "youtube music": ("YouTube Music", "com.google.android.apps.youtube.music"),
    "youtube": ("YouTube", "com.google.android.youtube"),
}


def kaydol(app, y):
    yol = os.path.join(app.user_data_dir, "muzik.txt")

    def secili():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                k = f.read().strip()
            return k if k in UYGULAMA else "youtube music"
        except Exception:
            return "youtube music"

    def act():
        from jnius import autoclass
        return autoclass("org.kivy.android.PythonActivity").mActivity

    def kurulu(pkg):
        try:
            return act().getPackageManager().getLaunchIntentForPackage(pkg) is not None
        except Exception:
            return False

    def tarayici(sorgu):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        it = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=" + quote(sorgu)))
        act().startActivity(it)

    def ac(anahtar, sorgu):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        MS = autoclass("android.provider.MediaStore")
        Uri = autoclass("android.net.Uri")
        ad, pkg = UYGULAMA[anahtar]
        if not kurulu(pkg):
            tarayici(sorgu)
            return ad + " telefonda kurulu değil, YouTube aramasını tarayıcıda açtım."
        if anahtar == "youtube":
            it = Intent(Intent.ACTION_VIEW, Uri.parse("https://www.youtube.com/results?search_query=" + quote(sorgu)))
        else:
            it = Intent(MS.INTENT_ACTION_MEDIA_PLAY_FROM_SEARCH)
            it.putExtra(MS.EXTRA_MEDIA_FOCUS, "vnd.android.cursor.item/*")
            it.putExtra("query", sorgu)
        it.setPackage(pkg)
        act().startActivity(it)
        return ad + " açılıyor: " + sorgu

    def calistir(soru, sorgu):
        sorgu = sorgu.strip()
        if not sorgu:
            app.yerel_cevap(soru, "Ne çalayım? Örnek: Tarkan çal")
            return
        try:
            cevap = ac(secili(), sorgu)
        except Exception as e:
            try:
                tarayici(sorgu)
                cevap = "Uygulama açılamadı (" + str(e)[:60] + "), tarayıcıda YouTube aramasını açtım."
            except Exception as e2:
                cevap = "Müzik açılamadı: " + str(e2)[:100]
        app.yerel_cevap(soru, cevap)

    def komut(soru, kucuk):
        s = soru.strip().rstrip(".!")
        nk = s.translate(TR).lower()
        m = re.match(r"^muzik uygulamasi\s*:\s*(.+)$", nk)
        if m:
            k = m.group(1).strip()
            if k not in UYGULAMA:
                app.yerel_cevap(soru, "Şunlardan birini yaz: spotify, youtube music, youtube")
                return True
            with open(yol, "w", encoding="utf-8") as f:
                f.write(k)
            app.yerel_cevap(soru, "Müzik uygulaması: " + UYGULAMA[k][0] + ". Artık 'Tarkan çal' yazman yeterli.")
            return True
        m = re.match(r"^(?:muzik|sarki)\s*:\s*(.+)$", nk)
        if m:
            calistir(soru, s.split(":", 1)[1])
            return True
        m = re.match(r"^(.+?)\s+cal$", nk)
        if m and len(m.group(1).split()) <= 6:
            calistir(soru, s.rsplit(None, 1)[0])
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Müzik", lambda: (app.git("sohbet"), app.yerel_cevap(
        "müzik", "Şöyle yaz: Tarkan çal\nUygulama seçmek için: müzik uygulaması: spotify"))))

    orig = app.yakinda

    def yakinda(ad):
        if ad == "Müzik":
            app.git("sohbet")
            Clock.schedule_once(lambda dt: setattr(app.girdi, "text", "müzik: "), 0.4)
        else:
            orig(ad)
    app.yakinda = yakinda
