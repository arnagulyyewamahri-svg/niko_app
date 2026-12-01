import os
import re
import json


def kaydol(app, y):
    yol = os.path.join(app.user_data_dir, "projeler.json")

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {"aktif": "", "p": {}}

    def yaz(d):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)

    def komut(soru, kucuk):
        s = soru.strip()
        k = kucuk.strip().rstrip(".!")
        m = re.match(r"^proje\s+not\s*:\s*(.+)$", s, re.I | re.S)
        if m:
            d = oku()
            if not d["aktif"]:
                app.yerel_cevap(soru, "Önce proje seç. Örnek: proje: İngilizce")
                return True
            d["p"][d["aktif"]].append(m.group(1).strip()[:300])
            d["p"][d["aktif"]] = d["p"][d["aktif"]][-40:]
            yaz(d)
            app.yerel_cevap(soru, d["aktif"] + " projesine not eklendi.")
            return True
        m = re.match(r"^proje\s*:\s*(.+)$", s, re.I)
        if m:
            ad = m.group(1).strip()[:30]
            d = oku()
            yeni = ad not in d["p"]
            d["p"].setdefault(ad, [])
            d["aktif"] = ad
            yaz(d)
            if yeni:
                app.yerel_cevap(soru, "Yeni proje açıldı: " + ad)
            else:
                son = d["p"][ad][-1] if d["p"][ad] else "henüz not yok"
                app.yerel_cevap(soru, ad + " projesine döndün. Son not: " + son)
            return True
        if k in ("proje kapat", "projeyi kapat"):
            d = oku()
            d["aktif"] = ""
            yaz(d)
            app.yerel_cevap(soru, "Proje kapatıldı.")
            return True
        if k in ("projeler", "projelerim"):
            d = oku()
            if not d["p"]:
                app.yerel_cevap(soru, "Henüz proje yok. Örnek: proje: İngilizce")
            else:
                app.yerel_cevap(soru, "\n".join(
                    ("* " if a == d["aktif"] else "- ") + a + " (%d not)" % len(n)
                    for a, n in d["p"].items()))
            return True
        if k in ("proje notları", "proje notlari"):
            d = oku()
            n = d["p"].get(d["aktif"], [])
            app.yerel_cevap(soru, "\n".join("%d. %s" % (i, x) for i, x in enumerate(n, 1))
                            if n else "Aktif projede not yok.")
            return True
        return False

    def talimat():
        d = oku()
        if not d["aktif"]:
            return ""
        n = d["p"].get(d["aktif"], [])[-10:]
        return " Kullanici su an '%s' projesi uzerinde calisiyor. Proje notlari: %s" % (
            d["aktif"], "; ".join(n)[:1000] or "yok")

    app.modul_komutlar.append(komut)
    app.modul_talimat.append(talimat)
