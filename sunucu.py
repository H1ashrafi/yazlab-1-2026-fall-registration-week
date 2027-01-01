import json
import os
import queue
import sys
import threading
import time
import webbrowser
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

KLASOR = os.path.dirname(os.path.abspath(__file__))
POLITIKALAR = ["FCFS", "SJF", "ONCELIK", "RR"]
ALT_SINIRLAR = {"isci_sayisi": 1, "kuantum_ms": 1, "baglam_ms": 0, "yaslanma_ms": 1}
CANLI = {"gunluk": [], "toplam": 0, "baslangic": 0.0, "sure": 0.0, "calisiyor": False, "tutarli": None}


def sonuclu(kayit, kod):
    return {**kayit, "durum": "RED", "kod": kod} if kod else {**kayit, "durum": "TAMAM"}


def slotlari(talep):
    kalemler = talep["kalemler"] if talep["tur"] == "paket" else [talep]
    return [(k["kaynak"], k["slot"]) for k in kalemler]


class Defter:
    def __init__(self, ayar):
        self.kota = {k["id"]: ayar["roller"][k["rol"]]["kota"] for k in ayar["kullanicilar"]}
        self.elde = dict.fromkeys(self.kota, 0)
        self.sahip = {(r["id"], s): None for r in ayar["kaynaklar"] for s in range(1, r["slot_sayisi"] + 1)}

    def uygula(self, talep):
        kisi, slotlar = talep["kullanici"], slotlari(talep)
        if talep["tur"] == "paket" and (len(slotlar) not in (2, 3) or len(set(slotlar)) < len(slotlar)):
            return "GECERSIZ_PAKET"
        if kisi not in self.kota or any(s not in self.sahip for s in slotlar):
            return "BULUNAMADI"
        if talep["tur"] == "iptal":
            if self.sahip[slotlar[0]] != kisi:
                return "SAHIP_DEGIL"
            self.sahip[slotlar[0]] = None
            self.elde[kisi] -= 1
            return None
        if any(self.sahip[s] is not None for s in slotlar):
            return "SLOT_DOLU"
        if self.elde[kisi] + len(slotlar) > self.kota[kisi]:
            return "KOTA_DOLU"
        for s in slotlar:
            self.sahip[s] = kisi
        self.elde[kisi] += len(slotlar)
        return None

    def tablo(self):
        tablo = {}
        for (kaynak, _), kisi in self.sahip.items():
            tablo.setdefault(kaynak, []).append(kisi)
        return tablo


def simule(ayar, talepler):
    politika, kuantum, baglam, yaslanma = (ayar[a] for a in ("politika", "kuantum_ms", "baglam_ms", "yaslanma_ms"))
    oncelik = {k["id"]: ayar["roller"][k["rol"]]["oncelik"] for k in ayar["kullanicilar"]}
    defter, an = Defter(ayar), 0
    gelecek = sorted(talepler, key=lambda t: (t["varis_ms"], t["no"]))
    kalan = {t["no"]: t["islem_ms"] for t in talepler}
    isciler, sonuncu = [None] * ayar["isci_sayisi"], [None] * ayar["isci_sayisi"]
    kuyruk, baslama, sonuclar, parcalar = [], {}, {}, []
    anlar = [{"an": 0, "kuyruk": [], "sahipler": defter.tablo()}]

    def secim_sirasi(t):
        if politika == "SJF":
            return t["islem_ms"], t["varis_ms"], t["no"]
        if politika == "ONCELIK":
            return -oncelik.get(t["kullanici"], 0) - (an - t["varis_ms"]) // yaslanma, t["varis_ms"], t["no"]
        return t["varis_ms"], t["no"]

    while gelecek or any(isciler):
        an = min([p["bitis"] for p in isciler if p] + [t["varis_ms"] for t in gelecek[:1]])
        donenler = []
        for p in sorted((p for p in isciler if p and p["bitis"] == an), key=lambda p: p["no"]):
            isciler[p["isci"] - 1] = None
            t = talepler[p["no"] - 1]
            if kalan[t["no"]]:
                donenler.append(t)
                continue
            kod = defter.uygula(t)
            p["sonuc"] = kod or "TAMAM"
            sonuclar[t["no"]] = sonuclu({"no": t["no"], "isci": p["isci"], "baslama_ms": baslama[t["no"]], "bitis_ms": an,
                                         "bekleme_ms": an - t["varis_ms"] - t["islem_ms"]}, kod)
        while gelecek and gelecek[0]["varis_ms"] == an:
            kuyruk.append(gelecek.pop(0))
        kuyruk += donenler
        for i in range(len(isciler)):
            if isciler[i] or not kuyruk:
                continue
            t = kuyruk.pop(0 if politika == "RR" else kuyruk.index(min(kuyruk, key=secim_sirasi)))
            gecis = sonuncu[i] not in (None, t["no"])
            calisma = an + baglam * gecis
            sure = min(kalan[t["no"]], kuantum) if politika == "RR" else kalan[t["no"]]
            kalan[t["no"]] -= sure
            baslama.setdefault(t["no"], calisma)
            sonuncu[i] = t["no"]
            isciler[i] = {"isci": i + 1, "no": t["no"], "an": an, "baslama": calisma, "bitis": calisma + sure, "gecis": gecis}
            parcalar.append(isciler[i])
        sirali = kuyruk if politika == "RR" else sorted(kuyruk, key=secim_sirasi)
        anlar.append({"an": an, "kuyruk": [t["no"] for t in sirali], "sahipler": defter.tablo()})
    satirlar = [sonuclar[t["no"]] for t in talepler]
    bekleme = [s["bekleme_ms"] for s in satirlar]
    tamam = sum(s["durum"] == "TAMAM" for s in satirlar)
    ozet = {"toplam_sure_ms": max([s["bitis_ms"] for s in satirlar], default=0), "toplam_bekleme_ms": sum(bekleme),
            "en_uzun_bekleme_ms": max(bekleme, default=0), "baglam_degisimi": sum(p["gecis"] for p in parcalar),
            "tamam": tamam, "red": len(satirlar) - tamam}
    return {"satirlar": satirlar, "ozet": ozet, "parcalar": parcalar, "anlar": anlar}


def sirala(kayitlar):
    return [{"sira": i, **k} for i, k in enumerate(kayitlar, 1)]


def canli(ayar, talepler, kayitlar):
    defter, is_kuyrugu = Defter(ayar), queue.Queue()
    kilitler = {a: threading.Lock() for a in [("k", k) for k in defter.kota] + [("s", *s) for s in defter.sahip]}
    for t in talepler:
        is_kuyrugu.put(t)

    def isci(no):
        while True:
            try:
                t = is_kuyrugu.get_nowait()
            except queue.Empty:
                return
            time.sleep(t["islem_ms"] / 1000)
            gerekenler = sorted(a for a in {("k", t["kullanici"]), *(("s", *s) for s in slotlari(t))} if a in kilitler)
            with ExitStack() as tutulanlar:
                for a in gerekenler:
                    tutulanlar.enter_context(kilitler[a])
                kayitlar.append(sonuclu({"no": t["no"], "isci": no}, defter.uygula(t)))

    is_parcaciklari = [threading.Thread(target=isci, args=(i + 1,)) for i in range(ayar["isci_sayisi"])]
    for p in is_parcaciklari:
        p.start()
    for p in is_parcaciklari:
        p.join()
    return sirala(kayitlar)


def tutarli_mi(ayar, talepler, gunluk):
    if sorted(g["no"] for g in gunluk) != [t["no"] for t in talepler]:
        return False
    if sorted(g["sira"] for g in gunluk) != list(range(1, len(gunluk) + 1)):
        return False
    defter = Defter(ayar)
    return all(sonuclu({}, defter.uygula(talepler[g["no"] - 1])) == {k: g[k] for k in ("durum", "kod") if k in g}
               for g in sorted(gunluk, key=lambda g: g["sira"]))


def oku(yol):
    with open(yol, encoding="utf-8-sig") as f:
        return f.read()


def talepleri_coz(metin):
    return [{**json.loads(s), "no": i} for i, s in enumerate((s for s in metin.splitlines() if s.strip()), 1)]


def senaryolar():
    klasorler = ["ornek"] + ["testler/" + a for a in sorted(os.listdir(os.path.join(KLASOR, "testler")))]
    return {k: {"baslangic": oku(os.path.join(KLASOR, k, "baslangic.json")),
                "talepler": oku(os.path.join(KLASOR, k, "talepler.jsonl"))} for k in klasorler}


def canli_baslat(ayar, talepler):
    if not CANLI["calisiyor"]:
        kayitlar = []
        CANLI.update(gunluk=kayitlar, toplam=len(talepler), baslangic=time.perf_counter(), calisiyor=True, tutarli=None)

        def calistir():
            try:
                CANLI["tutarli"] = tutarli_mi(ayar, talepler, canli(ayar, talepler, kayitlar))
            finally:
                CANLI.update(sure=time.perf_counter() - CANLI["baslangic"], calisiyor=False)

        threading.Thread(target=calistir, daemon=True).start()
    return canli_durumu()


def canli_durumu():
    gunluk = sirala(list(CANLI["gunluk"]))
    sure = time.perf_counter() - CANLI["baslangic"] if CANLI["calisiyor"] else CANLI["sure"]
    tamam = sum(g["durum"] == "TAMAM" for g in gunluk)
    return {"islenen": len(gunluk), "toplam": CANLI["toplam"], "sure_ms": round(sure * 1000), "calisiyor": CANLI["calisiyor"],
            "tutarli": CANLI["tutarli"], "tamam": tamam, "red": len(gunluk) - tamam, "gunluk": gunluk}


def api(istek):
    if istek["islem"] == "senaryolar":
        return {"politikalar": POLITIKALAR, "senaryolar": senaryolar()}
    if istek["islem"] == "durum":
        return canli_durumu()
    ayar = {**json.loads(istek["baslangic"]), **istek.get("ayar", {})}
    if ayar["politika"] not in POLITIKALAR or any(type(ayar[a]) is not int or ayar[a] < alt for a, alt in ALT_SINIRLAR.items()):
        raise ValueError("GECERSIZ_PARAMETRE")
    talepler = talepleri_coz(istek["talepler"])
    if istek["islem"] == "canli":
        return canli_baslat(ayar, talepler)
    hepsi = {p: simule({**ayar, "politika": p}, talepler) for p in POLITIKALAR}
    sonuclar = {p: [s.get("kod", "TAMAM") for s in r["satirlar"]] for p, r in hepsi.items()}
    return {**hepsi[ayar["politika"]], "ayar": {a: ayar[a] for a in ["politika", *ALT_SINIRLAR]}, "talepler": talepler,
            "karsilastirma": {p: {"ozet": r["ozet"], "sonuclar": sonuclar[p]} for p, r in hepsi.items()},
            "farkli": [t["no"] for i, t in enumerate(talepler) if len({sonuclar[p][i] for p in POLITIKALAR}) > 1]}


class Sunucu(ThreadingHTTPServer):
    allow_reuse_address = False


class Istek(BaseHTTPRequestHandler):
    def gonder(self, kod, tur, govde):
        self.send_response(kod)
        self.send_header("Content-Type", tur)
        self.send_header("Content-Length", str(len(govde)))
        self.end_headers()
        self.wfile.write(govde)

    def do_GET(self):
        if self.path != "/":
            return self.gonder(404, "text/plain", b"")
        with open(os.path.join(KLASOR, "arayuz.html"), "rb") as f:
            self.gonder(200, "text/html; charset=utf-8", f.read())

    def do_POST(self):
        try:
            cevap = api(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        except Exception as hata:
            cevap = {"hata": f"{type(hata).__name__}: {hata}"}
        self.gonder(200, "application/json", json.dumps(cevap).encode())

    def log_message(self, *_):
        pass


def arayuz():
    for port in range(8000, 8100):
        try:
            sunucu = Sunucu(("127.0.0.1", port), Istek)
            break
        except OSError:
            continue
    adres = f"http://127.0.0.1:{port}"
    print(adres, flush=True)
    webbrowser.open(adres)
    sunucu.serve_forever()


def komut_satiri(baslangic, talep_dosyasi, canli_mod):
    ayar, talepler = json.loads(oku(baslangic)), talepleri_coz(oku(talep_dosyasi))
    if canli_mod:
        satirlar = canli(ayar, talepler, [])
    else:
        sonuc = simule(ayar, talepler)
        satirlar = sonuc["satirlar"] + [{"ozet": sonuc["ozet"]}]
    sys.stdout.write("".join(json.dumps(s, separators=(",", ":")) + "\n" for s in satirlar))


def testler():
    hepsi_dogru = True
    for ad, dosyalar in senaryolar().items():
        ayar, talepler = json.loads(dosyalar["baslangic"]), talepleri_coz(dosyalar["talepler"])
        sonuc = simule(ayar, talepler)
        uretilen = sonuc["satirlar"] + [{"ozet": sonuc["ozet"]}]
        beklenen = [json.loads(s) for s in oku(os.path.join(KLASOR, ad, "beklenen.jsonl")).splitlines() if s.strip()]
        dogru = sum(all(u.get(k) == v for k, v in b.items()) for u, b in zip(uretilen, beklenen))
        tutarli = sum(tutarli_mi(ayar, talepler, canli(ayar, talepler, [])) for _ in range(3))
        hepsi_dogru &= dogru == len(beklenen) == len(uretilen) and tutarli == 3
        print(f"{ad:24} simulasyon {dogru}/{len(beklenen)} satir   canli gunluk {tutarli}/3 tutarli")
    print("SONUC:", "hepsi gecti" if hepsi_dogru else "HATA VAR")


if __name__ == "__main__":
    if sys.argv[1:] == ["test"]:
        testler()
    elif len(sys.argv) > 2:
        komut_satiri(sys.argv[1], sys.argv[2], "--canli" in sys.argv[3:])
    else:
        arayuz()
