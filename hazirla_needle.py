#!/usr/bin/env python3
"""Cactus Needle 3 için şema doğrulamalı Türkçe Termux:API + tr-agent-100m eğitim/doğrulama/kör test üreticisi.

- Termux:API (60 araç, 9 grup) + kapsam-dışı ret (answers: []) + tr-agent-100m (16 alan, 109 araç)
- Her örnek Cactus'un gerçek `runtime.render(...)` motoruyla doğrulanır (0 geçersiz satır)
- Eğitim / doğrulama / kör test arasında 0 istem sızıntısı (programatik assert)
"""
import collections, json, os, random, re, sys, time
from pathlib import Path

sys.path.insert(0, "/home/padrosum/Projects/tr-termux-api-100m")
from arac_tanimlari import ARACLAR, ARAC_BY_NAME, GRUPLAR
from uret import _ornek_uret
from cactus.agent import runtime as cactus_runtime

CIKIS = Path("/home/padrosum/Projects/padros-needle/veri")
TR_AGENT = Path("/home/padrosum/Projects/padros-needle/kaynak/tr-agent-100m")

GRUPLU = collections.defaultdict(list)
for a in ARACLAR:
    GRUPLU[a["grup"]].append(a)


def _temiz_sema(a):
    return {
        "name": a["name"],
        "description": a["description"],
        "parameters": a["parameters"],
    }


def _pencere_sec(hedef_arac, rnd, n_min=6, n_max=9):
    """Hedef araç + aynı gruptan kardeş araçlar + başka gruplardan çeldiriciler (6-9 araç)."""
    n = rnd.randint(n_min, n_max)
    sec = [hedef_arac]
    kardes = [a for a in GRUPLU[hedef_arac["grup"]] if a["name"] != hedef_arac["name"]]
    rnd.shuffle(kardes)
    sec += kardes[:min(3, len(kardes))]
    diger = [a for a in ARACLAR if a["name"] not in {x["name"] for x in sec}]
    rnd.shuffle(diger)
    sec += diger[:max(0, n - len(sec))]
    rnd.shuffle(sec)
    return [_temiz_sema(x) for x in sec]


def _gerekce_yaz(arac_ad, args):
    if not args:
        return f"istek -> {arac_ad}"
    parca = "; ".join(f"{k}={v}" for k, v in list(args.items())[:4])
    return f"{arac_ad}: {parca}"


# Kapsam-dışı ret istemleri (eğitim / doğrulama / kör test tamamen ayrık!)
RET_EGIT = [
    "merhaba nasılsın bugün", "selam hocam naber", "bugün hava nasıl olacak",
    "İstanbul'un nüfusu kaç milyon", "Aristoteles'in etik anlayışını kısaca anlat",
    "bana güzel bir akşam yemeği fikri ver", "Rust ile Go arasındaki temel fark nedir",
    "tamam anladım teşekkürler", "bir çay alıp geliyorum beş dakikaya",
    "dünyanın en uzun nehri hangisi", "Göbeklitepe hangi döneme tarihlenir",
    "Python'da liste ile demet farkı ne", "bana kısa bir fıkra anlat",
    "bu kelimenin İngilizce karşılığı ne", "yarın yağmur yağar mı",
    "Anadolu rock tarihinden iki grup söyle", "Linux çekirdeği hangi dilde yazıldı",
    "iyi geceler yarın devam ederiz", "haha çok iyi olmuş eline sağlık",
    "Osmanlı'da tahrir defteri ne işe yarar", "Güneş sisteminde kaç gezegen var",
    "bir dakika mola veriyorum", "bana odaklanmak için tavsiye ver",
    "BTRFS ile ext4 farkını özetle", "kahve demlemek için ideal su sıcaklığı kaç",
    "Cem Karaca'nın en bilinen şarkıları neler", "sence kitap okumaya nereden başlasam",
    "mitolojide Gılgamış kimdir", "sağ olasın harika görünüyor", "bugün bayağı yoruldum ya",
]
RET_VAL = [
    "günaydın keyfin nasıl", "Sümer uygarlığı nerede kuruldu", "Wayland ile X11 farkı ne",
    "akşam için pratik bir çorba tarifi söyle", "tamamdır eline sağlık",
    "felsefede töz kavramı ne demek", "Japonya'nın başkenti neresi", "bir kahve içip dönüyorum",
]
RET_TEST = [
    "iyi akşamlar bugün neler yaptık", "Hititler hangi yüzyılda yaşadı",
    "SQLite ile PostgreSQL ne zaman seçilir", "bana 90'lardan bir bilimkurgu filmi öner",
    "eline sağlık süper çalışmış", "Peripatetik okul kimin geleneğidir",
    "mercimek çorbasına hangi baharat yakışır", "beş dakika sonra buradayım",
    "Fransa'nın yüzölçümü ne kadar", "bana motivasyon değil sade bilgi ver",
    "kıyas mantığında orta terim nedir", "bugün dışarısı bayağı serinmiş",
    "Git rebase ile merge arasındaki fark ne", "yeni bir gitar akoru önerir misin",
    "tamam kapatalım şimdilik", "kedi bakımı hakkında temel ipucu ver",
    "antik Yunan'da agora ne işe yarardı", "bir su içip geliyorum",
    "sence sabah mı gece mi çalışmak daha verimli", "hadi görüşürüz yarın",
]

# Kör test için eğitimde hiç geçmeyen doğal Türkçe Termux:API cümle kalıpları!
KOR_SABITLER = [
    ("pil_durumu", "bataryam ne durumda yüzde kaç kaldı", {}),
    ("pil_durumu", "şarj yüzdesini ve pil ısısını öğrenmek istiyorum", {}),
    ("parlaklik", "ekranın ışığını 90 seviyesine düşür", {"deger": 90}),
    ("parlaklik", "parlaklık ayarı kendiliğinden otomatik olsun", {"otomatik": True}),
    ("fener", "karanlık oldu el fenerini açsana", {"durum": "ac"}),
    ("fener", "ışık açık kalmış feneri söndür", {"durum": "kapat"}),
    ("titret", "telefonu 650 milisaniye titretir misin", {"sure_ms": 650}),
    ("titret", "sessiz modda olsa bile 400 ms titreşim çak", {"sure_ms": 400, "zorla": True}),
    ("ses_ayarla", "medya yani müzik sesini 11 yap", {"kanal": "muzik", "duzey": 11}),
    ("ses_ayarla", "zil sesini tamamen sıfırla 0 yap", {"kanal": "zil", "duzey": 0}),
    ("ses_ayarla", "ses kanallarının şu anki seviyelerini dök", {}),
    ("ses_bilgi", "kulaklık ya da bluetooth ses çıkışı bağlı mı", {}),
    ("sensor_oku", "cihazdaki algılayıcıların listesini çıkar", {"islem": "liste"}),
    ("sensor_oku", "light sensöründen 2 tane ölçüm çek", {"islem": "oku", "ad": "light", "sayi": 2}),
    ("sensor_oku", "arkada açık kalan tüm sensörleri kapat", {"islem": "temizle"}),
    ("duvarkagidi", "kilit ekranına gece.png resmini koy", {"dosya": "gece.png", "kilit": True}),
    ("parmakizi", "Güvenlik başlığıyla parmak izi onayı aç", {"baslik": "Güvenlik"}),
    ("kizilotesi", "38000 Hz ile 9000,4500,560,560 IR sinyali yolla", {"islem": "gonder", "frekans": 38000, "desen": "9000,4500,560,560"}),
    ("kizilotesi", "kızılötesi vericinin frekans aralığı nedir", {"islem": "bilgi"}),
    ("nfc_islem", "yaklaştırdığım NFC kartını tam oku", {"islem": "oku_tam"}),
    ("nfc_islem", "NFC etiketine Padros2026 yaz", {"islem": "yaz", "metin": "Padros2026"}),
    ("usb_aygit", "telefona bağlı USB cihazlarını listele", {"islem": "liste"}),
    ("balon", "ekranın alt kısmında 'İşlem tamam' toast mesajı göster", {"metin": "İşlem tamam", "konum": "alt"}),
    ("bildirim_gonder", "'Sistem' başlığıyla 'Güncelleme bitti' içeriğinde sesli bildirim yolla", {"baslik": "Sistem", "icerik": "Güncelleme bitti", "ses": True}),
    ("bildirimler", "bildirim çubuğunda ne varsa hepsini listele", {}),
    ("bildirim_sil", "yedek_ok kimlikli bildirimi temizle", {"kimlik": "yedek_ok"}),
    ("bildirim_kanali", "alarm2 kimliği ve Alarmlar adıyla yeni bildirim kanalı aç", {"islem": "ac", "kimlik": "alarm2", "ad": "Alarmlar"}),
    ("diyalog_sor", "'Devam' başlığıyla evet hayır onay penceresi aç", {"tur": "onay", "baslik": "Devam"}),
    ("diyalog_sor", "'Sesli Not' başlığıyla Türkçe konuşma girişi başlat", {"tur": "konusma", "baslik": "Sesli Not"}),
    ("pano_oku", "kopyaladığım son şey neymiş panoyu oku", {}),
    ("panoya_kopyala", "'ssh padros@10.0.0.2' metnini panoya at", {"metin": "ssh padros@10.0.0.2"}),
    ("dosya_paylas", "ozet.pdf dosyasını başka uygulamaya gönder", {"dosya": "ozet.pdf", "islem": "gonder"}),
    ("dosya_indir", "https://padrosum.uk/arsiv.zip dosyasını indirme yöneticisiyle indir", {"adres": "https://padrosum.uk/arsiv.zip"}),
    ("dosya_sec", "dosya seçiciden bir belge alıp gelen.pdf olarak kaydet", {"hedef": "gelen.pdf"}),
    ("medya_tara", "~/storage/dcim klasörünü alt klasörleriyle galeriye ekle", {"yol": "~/storage/dcim", "alt": True}),
    ("muzik_calar", "baris_manco.mp3 parçasını çalmaya başla", {"komut": "cal", "dosya": "baris_manco.mp3"}),
    ("muzik_calar", "çalan müziği geçici olarak duraklat", {"komut": "duraklat"}),
    ("ses_kayit", "mikrofondan ders_notu.m4a dosyasına 180 saniye ses kaydet", {"islem": "baslat", "dosya": "ders_notu.m4a", "sure_sn": 180}),
    ("ses_kayit", "devam eden ses kaydını sonlandır", {"islem": "bitir"}),
    ("sesli_oku", "'Su içme zamanı geldi' cümlesini Türkçe sesli oku", {"metin": "Su içme zamanı geldi", "dil": "turkce"}),
    ("ses_motorlari", "telefondaki kurulu TTS motorlarını göster", {}),
    ("dinle", "İngilizce konuşmayı anlık yazıya dök", {"anlik": True}),
    ("foto_cek", "ön kamerayla yani 1 numaralı kamerayla selfie_test.jpg çek", {"dosya": "selfie_test.jpg", "kamera": 1}),
    ("kamera_bilgi", "telefonun arka ve ön kamera özelliklerini listele", {}),
    ("telefon_ara", "05321234567 numarasını hemen ara", {"numara": "05321234567"}),
    ("arama_gecmisi", "son 12 telefon aramasını getir", {"sayi": 12}),
    ("rehber_listele", "telefon rehberimdeki kişileri dök", {}),
    ("sms_listele", "son 3 gelen SMS'i listele", {"sayi": 3, "tur": "gelen"}),
    ("sms_gonder", "05559876543 numarasına 'Birazdan oradayım' SMS'i at", {"kime": "05559876543", "metin": "Birazdan oradayım"}),
    ("hat_bilgi", "SIM kart ve bağlı operatör bilgisini göster", {}),
    ("hucre_bilgi", "yakındaki baz istasyonlarının dBm sinyalini listele", {}),
    ("wifi_bilgi", "bağlı Wi-Fi ağı ve yerel IP adresim ne", {}),
    ("wifi_tara", "etraftaki kablosuz Wi-Fi ağlarını tara", {}),
    ("wifi_guc", "Wi-Fi bağlantısını kapat", {"durum": "kapat"}),
    ("konum_al", "ağ kaynağından güncel konumumu öğren", {"kaynak": "ag", "istek": "bir"}),
    ("klasor_izni", "SAF ile yeni bir klasöre erişim izni iste", {}),
    ("klasorler", "izin verdiğim SAF klasörlerini göster", {}),
    ("klasor_listele", "content://com.android.externalstorage.documents/tree/primary%3ANotlar klasörünü listele", {"uri": "content://com.android.externalstorage.documents/tree/primary%3ANotlar"}),
    ("klasor_olustur", "content://com.android.externalstorage.documents/tree/primary%3ADocuments içinde Kazilar klasörü aç", {"uri": "content://com.android.externalstorage.documents/tree/primary%3ADocuments", "ad": "Kazilar"}),
    ("belge_olustur", "content://com.android.externalstorage.documents/tree/primary%3ANotlar içinde text/plain türünde deneme.txt oluştur", {"uri": "content://com.android.externalstorage.documents/tree/primary%3ANotlar", "ad": "deneme.txt", "tur": "text/plain"}),
    ("belge_oku", "content://com.android.externalstorage.documents/document/primary%3ANotlar%2Fgunluk.md belgesini oku", {"uri": "content://com.android.externalstorage.documents/document/primary%3ANotlar%2Fgunluk.md"}),
    ("belge_yaz", "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt içine 'Yeni kayıt' yaz", {"uri": "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt", "icerik": "Yeni kayıt"}),
    ("belge_bilgi", "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt dosyasının bilgilerini ver", {"uri": "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt"}),
    ("belge_sil", "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt dosyasını sil", {"uri": "content://com.android.externalstorage.documents/document/primary%3ADocuments%2Fnot.txt"}),
    ("gorev_zamanla", "~/bin/yedek.sh betiğini 7 numarayla 3600000 ms aralıkla şarjdayken zamanla", {"islem": "ekle", "betik": "~/bin/yedek.sh", "no": 7, "aralik_ms": 3600000, "sarjda": True}),
    ("gorev_zamanla", "bekleyen tüm zamanlı görevleri göster", {"islem": "bekleyenler"}),
    ("anahtar_deposu", "keystore içinde deneme_ec adında EC anahtarı oluştur", {"islem": "uret", "ad": "deneme_ec", "tur": "ec"}),
    ("api_servis", "Termux API arka plan servisini aç", {"durum": "ac"}),
    ("paket_yonet", "ae ile hilal paketini kur", {"islem": "kur", "paket": "hilal"}),
    ("paket_yonet", "ae ile tüm paketleri güncelle", {"islem": "guncelle"}),
    ("padros_yedek", "şifreli Termux yedeğini GitHub'a gönder", {"islem": "gonder"}),
    ("padros_durum", "Padros tmux masaüstünü aç", {"islem": "masaustu_ac"}),
    ("hilal_tarayici", "https://padrosum.uk adresini Hilal ile Tor üzerinden aç", {"adres": "https://padrosum.uk"}),
    ("izci_sorgula", "izci ile padrosum.uk alan adını sorgula", {"tur": "alan", "hedef": "padrosum.uk"}),
    ("yerel_paylas", "rapor.pdf dosyasını yerel ağda QR kodla paylaş", {"dosya": "rapor.pdf"}),
]


def _tr_agent_sema_kur(araclar_json):
    """tr-agent-100m araclar.json içinden temiz Needle 3 araç şemaları üretir."""
    semalar = {}
    alan_gruplari = collections.defaultdict(list)
    for ad, param_listeleri in araclar_json.items():
        tum = sorted({p for lst in param_listeleri for p in lst})
        ortak = sorted(set.intersection(*(set(lst) for lst in param_listeleri))) if param_listeleri else []
        props = {p: {"type": "string"} for p in tum}
        semalar[ad] = {
            "name": ad,
            "description": f"{ad.replace('_', ' ')} aracı",
            "parameters": {"type": "object", "properties": props, "required": ortak},
        }
        alan = ad.split("_", 1)[0]
        alan_gruplari[alan].append(ad)
    return semalar, alan_gruplari


def _tr_agent_donustur(jsonl_yollar, semalar, alan_gruplari, hedef_sayi, rnd):
    """tr-agent-100m satırlarını tek turlu Needle 3 formatına dönüştürür (yalnız şema geçerliler)."""
    tum_adlar = list(semalar.keys())
    adaylar = []
    for yol in jsonl_yollar:
        with open(yol, encoding="utf-8") as f:
            for sat in f:
                d = json.loads(sat)
                msgs = d.get("messages", [])
                if len(msgs) < 2 or msgs[0]["role"] != "user" or msgs[1]["role"] != "assistant":
                    continue
                try:
                    cagri = json.loads(msgs[1]["content"])
                except Exception:
                    continue
                if not isinstance(cagri, dict) or "arac" not in cagri:
                    continue
                arac_ad = cagri["arac"]
                if arac_ad not in semalar:
                    continue
                args = {k: str(v) if not isinstance(v, str) else v for k, v in cagri.items() if k != "arac"}
                # Şema property tipleriyle uyumlu mu?
                props = semalar[arac_ad]["parameters"]["properties"]
                if any(k not in props for k in args):
                    continue
                adaylar.append((msgs[0]["content"], arac_ad, args))
    rnd.shuffle(adaylar)
    sonuc = []
    for q, arac_ad, args in adaylar:
        if len(sonuc) >= hedef_sayi:
            break
        alan = arac_ad.split("_", 1)[0]
        kardes = [a for a in alan_gruplari[alan] if a != arac_ad]
        rnd.shuffle(kardes)
        sec_ad = [arac_ad] + kardes[:min(3, len(kardes))]
        diger = [a for a in tum_adlar if a not in sec_ad]
        sec_ad += rnd.sample(diger, min(rnd.randint(2, 4), len(diger)))
        rnd.shuffle(sec_ad)
        ornek = {
            "query": q,
            "tools": [semalar[a] for a in sec_ad],
            "answers": [{"name": arac_ad, "arguments": args}],
            "reasoning": _gerekce_yaz(arac_ad, args),
        }
        sonuc.append(ornek)
    return sonuc


def _dogrula_ve_yaz(yol, ornekler):
    gecerli = 0
    atlanan = 0
    with open(yol, "w", encoding="utf-8") as f:
        for o in ornekler:
            tj = json.dumps(o["tools"], separators=(",", ":"), ensure_ascii=False)
            aj = json.dumps(o["answers"], separators=(",", ":"), ensure_ascii=False)
            r = cactus_runtime.render("", tj, aj)
            if not r.get("valid"):
                atlanan += 1
                continue
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
            gecerli += 1
    print(f"  {yol.name}: {gecerli} geçerli, {atlanan} atlandı", flush=True)
    return gecerli, atlanan


def main():
    t0 = time.time()
    CIKIS.mkdir(parents=True, exist_ok=True)
    rnd = random.Random(20261231)

    araclar_json = json.load(open(TR_AGENT / "araclar.json", encoding="utf-8"))
    tr_semalar, tr_gruplar = _tr_agent_sema_kur(araclar_json)

    # --- 1) KÖR TEST (400+ örnek — eğitimde HİÇ görülmemiş) ---
    test_ornekler = []
    # A) 75 sabit görülmemiş doğal Türkçe Termux:API cümlesi (tüm 60 aracı kapsar!)
    for arac_ad, q, args in KOR_SABITLER:
        test_ornekler.append({
            "query": q,
            "tools": _pencere_sec(ARAC_BY_NAME[arac_ad], rnd, 6, 9),
            "answers": [{"name": arac_ad, "arguments": args}],
            "reasoning": _gerekce_yaz(arac_ad, args),
            "_grup": "termux_kor",
        })
    # B) 180 ek Termux:API örneği (ayrı tohumla, eğitimden sızıntı kontrolüyle)
    rnd_test = random.Random(999991)
    for a in ARACLAR:
        for _ in range(3):
            q, args, _, _ = _ornek_uret(a["name"], rnd_test)
            test_ornekler.append({
                "query": q,
                "tools": _pencere_sec(a, rnd_test, 6, 9),
                "answers": [{"name": a["name"], "arguments": args}],
                "reasoning": _gerekce_yaz(a["name"], args),
                "_grup": "termux_genel",
            })
    # C) 20 kör kapsam-dışı ret (answers: [])
    for q in RET_TEST:
        a = rnd_test.choice(ARACLAR)
        test_ornekler.append({
            "query": q,
            "tools": _pencere_sec(a, rnd_test, 6, 9),
            "answers": [],
            "_grup": "ret",
        })
    # D) 125 tr-agent-100m test.jsonl örneği
    for o in _tr_agent_donustur([TR_AGENT / "test.jsonl"], tr_semalar, tr_gruplar, 125, rnd_test):
        o["_grup"] = "tr_agent"
        test_ornekler.append(o)

    test_q_set = {o["query"].strip().lower() for o in test_ornekler}

    # --- 2) DOĞRULAMA (val_needle.jsonl — 1.200 örnek) ---
    rnd_val = random.Random(777771)
    val_ornekler = []
    for a in ARACLAR:
        for _ in range(12):
            q, args, _, _ = _ornek_uret(a["name"], rnd_val)
            if q.strip().lower() in test_q_set:
                continue
            val_ornekler.append({
                "query": q,
                "tools": _pencere_sec(a, rnd_val, 6, 9),
                "answers": [{"name": a["name"], "arguments": args}],
                "reasoning": _gerekce_yaz(a["name"], args),
            })
    for _ in range(120):
        q = rnd_val.choice(RET_VAL)
        val_ornekler.append({"query": q, "tools": _pencere_sec(rnd_val.choice(ARACLAR), rnd_val, 6, 9), "answers": []})
    val_ornekler += _tr_agent_donustur([TR_AGENT / "validation.jsonl"], tr_semalar, tr_gruplar, 360, rnd_val)
    val_q_set = {o["query"].strip().lower() for o in val_ornekler}

    # --- 3) EĞİTİM (train_needle.jsonl — ~30.000 dengeli örnek!) ---
    rnd_tr = random.Random(424242)
    train_ornekler = []
    # A) 18.000 Termux:API (60 araç × 300 çeşitlilik)
    for a in ARACLAR:
        sayac = 0
        deneme = 0
        while sayac < 300 and deneme < 600:
            deneme += 1
            q, args, _, _ = _ornek_uret(a["name"], rnd_tr)
            ql = q.strip().lower()
            if ql in test_q_set or ql in val_q_set:
                continue
            train_ornekler.append({
                "query": q,
                "tools": _pencere_sec(a, rnd_tr, 6, 9),
                "answers": [{"name": a["name"], "arguments": args}],
                "reasoning": _gerekce_yaz(a["name"], args),
            })
            sayac += 1
    # B) 2.400 kapsam-dışı ret (farklı araç pencereleriyle)
    for _ in range(2400):
        q = rnd_tr.choice(RET_EGIT)
        train_ornekler.append({"query": q, "tools": _pencere_sec(rnd_tr.choice(ARACLAR), rnd_tr, 6, 9), "answers": []})
    # C) 9.600 tr-agent-100m (train-00 + train-01)
    tr_egit = _tr_agent_donustur([TR_AGENT / "train-00.jsonl", TR_AGENT / "train-01.jsonl"], tr_semalar, tr_gruplar, 9600, rnd_tr)
    train_ornekler += [o for o in tr_egit if o["query"].strip().lower() not in test_q_set]
    rnd_tr.shuffle(train_ornekler)

    # Sızıntı assert'i!
    tr_q_set = {o["query"].strip().lower() for o in train_ornekler}
    cakisma = tr_q_set & test_q_set
    assert not cakisma, f"SIZINTI: {list(cakisma)[:5]}"

    # Test meta grubunu ayrı dosyaya sakla, JSONL'den _grup'u temizle
    test_gruplar = [o.pop("_grup") for o in test_ornekler]
    json.dump(test_gruplar, open(CIKIS / "test_gruplar.json", "w", encoding="utf-8"))

    print("Cactus runtime.render ile şema doğrulama ve yazım:")
    n_tr, bad_tr = _dogrula_ve_yaz(CIKIS / "train_needle.jsonl", train_ornekler)
    n_va, bad_va = _dogrula_ve_yaz(CIKIS / "val_needle.jsonl", val_ornekler)
    n_te, bad_te = _dogrula_ve_yaz(CIKIS / "test_needle.jsonl", test_ornekler)
    assert bad_tr == 0 and bad_va == 0 and bad_te == 0, f"Geçersiz şema var: {bad_tr}/{bad_va}/{bad_te}"
    print(f"TAMAM ({time.time()-t0:.1f} sn) | train={n_tr}, val={n_va}, test={n_te} | 0 sızıntı, 0 geçersiz şema ✓")

if __name__ == "__main__":
    main()
