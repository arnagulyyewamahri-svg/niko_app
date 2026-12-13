import os
import re
import json

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")
DURAK = {"bir", "ve", "ile", "bu", "su", "o", "ne", "mi", "mu", "de", "da", "icin",
         "gecen", "neydi", "bahsettigim"}


def norm(t):
    return t.translate(TR).lower()


def kaydol(app, y):
    d = app.user_data_dir

    def json_oku(ad, var):
        try:
            with open(os.path.join(d, ad), "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return var

    def kaynaklar():
        out = []
        for x in json_oku("bilgi.json", []):
            out.append(("Hafıza", "[%s] %s" % (x.get("t", ""), x.get("m", ""))))
        for n in app.notlari_oku():
            out.append(("Not", n))
        for ad, l in json_oku("projeler.json", {"p": {}}).get("p", {}).items():
            for n in l:
                out.append(("Proje " + ad, n))
        for g in app.gecmis[-100:]:
            out.append(("Sohbet", g["u"].replace("[Görsel] ", "")[:120] + " -> " + g["n"][:160].replace("\n", " ")))
        return out

    def ara(sorgu):
        kelime = [k for k in re.findall(r"\w+", norm(sorgu)) if k not in DURAK and len(k) > 1]
        if not kelime:
            return None
        sonuc = []
        for tur, metin in kaynaklar():
            nm = norm(metin)
            puan = sum(1 for k in kelime if k in nm)
            if puan:
                sonuc.append((puan, tur, metin))
        sonuc.sort(key=lambda x: -x[0])
        return sonuc[:5]

    def komut(soru, kucuk):
        m = re.match(r"^echo\s*:\s*(.+)$", soru.strip(), re.I | re.S)
        if not m:
            return False
        r = ara(m.group(1))
        if r is None:
            app.yerel_cevap(soru, "Aranacak bir kelime yaz. Örnek: echo: uçak")
        elif not r:
            app.yerel_cevap(soru, "Hiçbir kayıtta bulamadım.")
        else:
            app.yerel_cevap(soru, "\n\n".join("%s: %s" % (t, mt[:200]) for _, t, mt in r))
        return True

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Echo arama", lambda: (app.git("sohbet"),
                           app.yerel_cevap("echo", "Aramak için yaz: echo: kelime"))))
