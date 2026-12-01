import os
import re
import json
import random

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def norm(t):
    return re.sub(r"\s+", " ", t.translate(TR).lower().strip().rstrip(".!?"))


def kaydol(app, y):
    yol = os.path.join(app.user_data_dir, "kelime.json")
    durum = {"w": None, "d": 0, "y": 0}

    def oku():
        try:
            with open(yol, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return []

    def yaz(l):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(l[-500:], f, ensure_ascii=False)

    def sec():
        l = oku()
        if not l:
            return None
        return random.choices(l, weights=[1 + 2 * x.get("y", 0) for x in l])[0]

    def sonuc():
        t = durum["d"] + durum["y"]
        return "Test bitti. %d doğru, %d yanlış." % (durum["d"], durum["y"]) if t else "Test bitti."

    def komut(soru, kucuk):
        s = soru.strip()
        nk = norm(s)
        if durum["w"] is not None:
            if nk in ("dur", "bitir", "kelime bitir"):
                durum["w"] = None
                app.yerel_cevap(soru, sonuc())
                return True
            w = durum["w"]
            kabul = [norm(a) for a in re.split(r"[/,]", w["t"])]
            l = oku()
            ok = nk in kabul
            for x in l:
                if x["e"] == w["e"]:
                    if ok:
                        x["d"] = x.get("d", 0) + 1
                    else:
                        x["y"] = x.get("y", 0) + 1
            yaz(l)
            durum["d" if ok else "y"] += 1
            sonraki = sec()
            durum["w"] = sonraki
            bas = "Doğru!" if ok else "Yanlış. Doğrusu: " + w["t"]
            app.yerel_cevap(soru, bas + "\nSıradaki: " + sonraki["e"] + " nedir? ('dur' yaz, bitir)")
            return True
        m = re.match(r"^kelime\s*:\s*(.+?)\s*=\s*(.+)$", s, re.I | re.S)
        if m:
            e, t = m.group(1).strip()[:40], m.group(2).strip()[:60]
            l = oku()
            if any(norm(x["e"]) == norm(e) for x in l):
                app.yerel_cevap(soru, "Bu kelime zaten var.")
            else:
                l.append({"e": e, "t": t, "d": 0, "y": 0})
                yaz(l)
                app.yerel_cevap(soru, "Kelime eklendi (%d kelime). Örnek test: kelime test" % len(l))
            return True
        if nk in ("kelime test", "kelime testi", "test"):
            w = sec()
            if w is None:
                app.yerel_cevap(soru, "Önce kelime ekle. Örnek: kelime: apple = elma")
                return True
            durum.update(w=w, d=0, y=0)
            app.yerel_cevap(soru, "Test başladı. 'dur' yazınca biter.\n" + w["e"] + " nedir?")
            return True
        if nk in ("kelimeler", "kelimelerim"):
            l = oku()
            app.yerel_cevap(soru, "\n".join("%d. %s = %s (%d/%d)" % (i, x["e"], x["t"], x.get("d", 0), x.get("y", 0))
                                           for i, x in enumerate(l, 1)) or "Henüz kelime yok.")
            return True
        m = re.match(r"^kelime sil\s*:\s*(\d+)$", nk)
        if m:
            l = oku()
            n = int(m.group(1))
            if 1 <= n <= len(l):
                x = l.pop(n - 1)
                yaz(l)
                app.yerel_cevap(soru, "Silindi: " + x["e"])
            else:
                app.yerel_cevap(soru, "Geçerli numara yaz. 'kelimeler' ile bak.")
            return True
        return False

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Kelime testi", lambda: (app.git("sohbet"), app.yerel_cevap("kelime test", "Test için 'kelime test' yaz."))))
