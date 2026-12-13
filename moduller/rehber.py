import re

TR = str.maketrans("çğıöşüÇĞİÖŞÜ", "cgiosuCGIOSU")


def kaydol(app, y):
    def izin():
        from android.permissions import check_permission, request_permissions, Permission
        if check_permission(Permission.READ_CONTACTS):
            return True
        request_permissions([Permission.READ_CONTACTS])
        return False

    def sorgula(q):
        from jnius import autoclass
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        Phone = autoclass("android.provider.ContactsContract$CommonDataKinds$Phone")
        cur = act.getContentResolver().query(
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
        isim = re.split(r"['’]", isim.strip())[0].strip()
        q = isim
        while len(q) >= 3:
            s = sorgula(q)
            if s:
                return s
            q = q[:-1]
        return []

    def tuslat(no):
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        it = Intent(Intent.ACTION_DIAL, Uri.parse("tel:" + Uri.encode(no)))
        act.startActivity(it)

    def komut(soru, kucuk):
        s = soru.strip().rstrip(".!")
        nk = s.translate(TR).lower()
        sadece = False
        m = re.match(r"^rehber\s*:\s*(.+)$", s, re.I)
        if m:
            isim, sadece = m.group(1), True
        else:
            m = re.match(r"^(.+?)\s+ara$", s, re.I) or re.match(r"^ara\s+(.+)$", s, re.I)
            if not m or len(m.group(1).split()) > 3 or nk.startswith("ara:"):
                return False
            isim = m.group(1)
        try:
            if not izin():
                app.yerel_cevap(soru, "Rehber izni istendi. İzin verdikten sonra komutu tekrar yaz.")
                return True
            sonuc = bul(isim)
        except Exception as e:
            app.yerel_cevap(soru, "Rehber açılamadı: " + str(e)[:120])
            return True
        if not sonuc:
            if sadece:
                app.yerel_cevap(soru, "Rehberde '" + isim + "' bulamadım.")
                return True
            return False
        if len(sonuc) == 1 and not sadece:
            ad, no = sonuc[0]
            try:
                tuslat(no)
                app.yerel_cevap(soru, "%s aranıyor: %s. Yeşil tuşa bas." % (ad, no))
            except Exception as e:
                app.yerel_cevap(soru, "Arama ekranı açılamadı: " + str(e)[:120])
            return True
        liste = "\n".join("%s: %s" % (a, n) for a, n in sonuc[:6])
        app.yerel_cevap(soru, ("Birden fazla kişi var, tam adıyla yaz:\n" if not sadece else "") + liste)
        return True

    app.modul_komutlar.append(komut)
    app.modul_menu.append(("Rehber", lambda: (app.git("sohbet"),
                           app.yerel_cevap("rehber", "Şöyle yaz: Anne ara  ya da  rehber: Ahmet"))))
