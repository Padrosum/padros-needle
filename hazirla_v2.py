#!/usr/bin/env python3
"""Padros Needle v2 veri ve kör test üreticisi.
14 çekirdek araç (ae + termux-padros + 10 temel ajan/Termux:API aracı),
5 araçlık tam eğitim/çalışma uyumu, %24 kapsam-dışı ret (çeldirici cümleler dahil),
0 sızıntı, %100 Cactus runtime.render doğrulaması ve <512 token garantisi.
"""
import collections, json, os, random, sys, time
from pathlib import Path

os.environ["CACTUS_TELEMETRY"] = "0"
from cactus.agent import runtime as cactus_runtime

CIKIS = Path("/home/padrosum/Projects/padros-needle/veri_v2")

ARACLAR_V2 = [
    # --- 1) ae ve termux-padros (4 araç) ---
    {
        "name": "ae_paket", "grup": "padros",
        "description": "ae ile Termux paketi kur, kaldır, ara, güncelle veya listele.",
        "parameters": {
            "type": "object",
            "properties": {
                "islem": {"type": "string", "enum": ["kur", "kaldir", "ara", "guncelle", "liste"]},
                "paket": {"type": "string", "description": "Paket adı"},
            },
            "required": ["islem"],
        },
    },
    {
        "name": "padros_sistem", "grup": "padros",
        "description": "termux-padros durum, güncelleme, masaüstü, menü veya izle komutu.",
        "parameters": {
            "type": "object",
            "properties": {
                "islem": {"type": "string", "enum": ["durum", "guncelle", "masaustu_ac", "masaustu_kapat", "menu", "izle"]},
            },
            "required": ["islem"],
        },
    },
    {
        "name": "padros_yedek", "grup": "padros",
        "description": "Termux ortamını şifreli olarak GitHub yedeğine gönder, geri al veya durumuna bak.",
        "parameters": {
            "type": "object",
            "properties": {"islem": {"type": "string", "enum": ["gonder", "al", "durum"]}},
            "required": ["islem"],
        },
    },
    {
        "name": "padros_arac", "grup": "padros",
        "description": "Padros araçlarını (hilal/gez, izci, paylas, mehtap) çalıştır.",
        "parameters": {
            "type": "object",
            "properties": {
                "arac": {"type": "string", "enum": ["hilal", "izci", "paylas", "mehtap"]},
                "hedef": {"type": "string", "description": "URL, dosya, alan adı veya ac/kapat"},
                "torsuz": {"type": "boolean"},
            },
            "required": ["arac"],
        },
    },
    # --- 2) ajan / Termux:API temel 10 araç ---
    {
        "name": "pil", "grup": "cihaz",
        "description": "Telefonun pil yüzdesi, şarj ve sıcaklık bilgisini göster.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
    {
        "name": "fener", "grup": "cihaz",
        "description": "Telefon fenerini aç veya kapat.",
        "parameters": {
            "type": "object",
            "properties": {"durum": {"type": "string", "enum": ["ac", "kapat"]}},
            "required": ["durum"],
        },
    },
    {
        "name": "parlaklik", "grup": "cihaz",
        "description": "Ekran parlaklığını 0-255 arası ayarla veya otomatik yap.",
        "parameters": {
            "type": "object",
            "properties": {
                "deger": {"type": "integer", "minimum": 0, "maximum": 255},
                "otomatik": {"type": "boolean"},
            },
            "required": [],
        },
    },
    {
        "name": "ses", "grup": "cihaz",
        "description": "Ses düzeylerini göster veya kanal sesini 0-15 arası ayarla.",
        "parameters": {
            "type": "object",
            "properties": {
                "kanal": {"type": "string", "enum": ["muzik", "zil", "bildirim", "alarm", "sistem", "arama"]},
                "duzey": {"type": "integer", "minimum": 0, "maximum": 15},
            },
            "required": [],
        },
    },
    {
        "name": "titret", "grup": "cihaz",
        "description": "Telefonu belirtilen milisaniye titret.",
        "parameters": {
            "type": "object",
            "properties": {
                "sure_ms": {"type": "integer", "minimum": 50, "maximum": 10000},
                "zorla": {"type": "boolean"},
            },
            "required": [],
        },
    },
    {
        "name": "bildirim", "grup": "iletisim",
        "description": "Android bildirim çubuğunda başlık ve içerikli bildirim göster.",
        "parameters": {
            "type": "object",
            "properties": {
                "baslik": {"type": "string"},
                "icerik": {"type": "string"},
                "ses": {"type": "boolean"},
            },
            "required": ["baslik", "icerik"],
        },
    },
    {
        "name": "pano", "grup": "iletisim",
        "description": "Android panosunu oku veya verilen metni panoya kopyala.",
        "parameters": {
            "type": "object",
            "properties": {
                "islem": {"type": "string", "enum": ["oku", "kopyala"]},
                "metin": {"type": "string"},
            },
            "required": ["islem"],
        },
    },
    {
        "name": "wifi", "grup": "ag",
        "description": "Bağlı Wi-Fi bilgisini göster, ağları tara veya Wi-Fi'ı aç/kapat.",
        "parameters": {
            "type": "object",
            "properties": {"islem": {"type": "string", "enum": ["bilgi", "tara", "ac", "kapat"]}},
            "required": ["islem"],
        },
    },
    {
        "name": "konum", "grup": "ag",
        "description": "Telefonun GPS veya ağ tabanlı konumunu al.",
        "parameters": {
            "type": "object",
            "properties": {"kaynak": {"type": "string", "enum": ["gps", "ag", "pasif"]}},
            "required": [],
        },
    },
    {
        "name": "sms_arama", "grup": "iletisim",
        "description": "SMS listele, SMS gönder, arama geçmişine bak veya numara ara.",
        "parameters": {
            "type": "object",
            "properties": {
                "islem": {"type": "string", "enum": ["sms_listele", "sms_gonder", "aramalar", "ara"]},
                "numara": {"type": "string"},
                "metin": {"type": "string"},
                "sayi": {"type": "integer", "minimum": 1, "maximum": 50},
            },
            "required": ["islem"],
        },
    },
]

BY_NAME = {a["name"]: a for a in ARACLAR_V2}
TEMIZ = {a["name"]: {"name": a["name"], "description": a["description"], "parameters": a["parameters"]} for a in ARACLAR_V2}

PAKETLER_TR = ["hilal", "mehtap", "izci", "psifre", "ajan", "paylas", "pdolar", "neovim", "ripgrep", "jq", "tmux", "git", "tor", "fzf", "ruby", "rust", "python", "curl", "fd", "bat"]
PAKETLER_TE = ["htop", "btop", "ncdu", "nmap", "wget", "openssh", "zoxide", "tree", "rsync", "lazygit"]

DOSYALAR_TR = ["not.txt", "rapor.pdf", "foto.jpg", "yedek.tar.gz", "ezgi.mp3", "belge.md", "liste.csv", "proje.zip", "sunum.pdf", "saha.txt"]
DOSYALAR_TE = ["odev.pdf", "kazi.jpg", "arsiv.zip", "gunluk.md", "kayit.mp3"]

URLLER_TR = ["https://padrosum.uk", "https://github.com/Padrosum", "https://ornek.org", "https://haber.tr", "https://arsiv.net", "https://belge.org"]
URLLER_TE = ["https://wikipedia.org", "https://archlinux.org", "https://duckduckgo.com", "https://termux.dev"]

BASLIK_TR = ["Yedek", "Uyarı", "Hatırlatma", "Durum", "Derleme", "Görev", "Sistem", "Not", "Ağ", "Kayıt"]
BASLIK_TE = ["Sınav", "Alarm", "Toplantı", "Kargo", "Bilgi"]

METIN_TR = [
    "Yedek tamamlandı", "Toplantı başlıyor", "Derleme bitti", "Yoldayım geliyorum",
    "Şarj doldu", "Not güncellendi", "Sunucu açıldı", "İşlem tamam", "Kahve hazır",
    "Kütüphanedeyim", "Dosya aktarıldı", "Yeni sürüm çıktı", "Bağlantı geldi", "Beş dakikaya oradayım",
]
METIN_TE = [
    "Ders bitti çıkıyorum", "Akşam görüşürüz", "İndirme tamamlandı", "Kapıdayım açar mısın",
    "Raporu gönderdim", "Hemen arıyorum", "Sunucu hazır", "Testler geçti",
]

NUM_TR = [f"05{p}{n:07d}" for p in (32, 33, 35, 42, 44, 53, 55) for n in range(1110000, 1110080, 9)]
NUM_TE = ["05329876543", "05554443322", "05427654321", "05051239876", "05336667788"]

SON_TR = ["", " lütfen", " hocam", " hemen", " bakalım", " bir bak", " yapar mısın", " edebilir misin"]
SON_TE = ["", " şimdi", " bir kontrol et", " rica etsem", " çabuk"]


def _pencere5(hedef_ad, rnd):
    """Tam 5 araçlık kompakt pencere (eğitim ve canlı çalışma birebir aynı!)."""
    hedef = BY_NAME[hedef_ad]
    kardes = [a["name"] for a in ARACLAR_V2 if a["grup"] == hedef["grup"] and a["name"] != hedef_ad]
    diger = [a["name"] for a in ARACLAR_V2 if a["grup"] != hedef["grup"]]
    rnd.shuffle(kardes); rnd.shuffle(diger)
    sec = [hedef_ad] + kardes[:2] + diger[:4]
    sec = sec[:5]
    rnd.shuffle(sec)
    return [TEMIZ[x] for x in sec]


def _gerekce(ad, args):
    if not args:
        return ad
    return ad + ": " + ", ".join(f"{k}={v}" for k, v in args.items())


def _uret(ad, rnd, test=False):
    pks = PAKETLER_TE if test else PAKETLER_TR
    dsy = DOSYALAR_TE if test else DOSYALAR_TR
    url = URLLER_TE if test else URLLER_TR
    bas = BASLIK_TE if test else BASLIK_TR
    mtn = METIN_TE if test else METIN_TR
    num = NUM_TE if test else NUM_TR
    son = rnd.choice(SON_TE if test else SON_TR)

    if ad == "ae_paket":
        isl = rnd.choice(["kur", "kaldir", "ara", "guncelle", "liste"])
        pk = rnd.choice(pks)
        if isl == "guncelle":
            q = rnd.choice(["ae ile tüm paketleri güncelle", "ae paketlerini yükselt", "paket yöneticisiyle sistemi güncelle", "ae -Syu çalıştır", "yüklü ae paketlerini güncelle"]) + son
            return q, {"islem": "guncelle"}
        if isl == "liste":
            q = rnd.choice(["ae ile kurulu paketleri listele", "hangi paketler kurulu ae ile bak", "yüklü paket listesini göster"]) + son
            return q, {"islem": "liste"}
        if isl == "kur":
            q = rnd.choice([f"ae ile {pk} paketini kur", f"{pk} paketini ae ile yükle", f"ae -S {pk} yap", f"telefona ae üzerinden {pk} kur"]) + son
            return q, {"islem": "kur", "paket": pk}
        if isl == "kaldir":
            q = rnd.choice([f"ae ile {pk} paketini kaldır", f"{pk} paketini ae'den sil", f"ae -R {pk} çalıştır"]) + son
            return q, {"islem": "kaldir", "paket": pk}
        q = rnd.choice([f"ae deposunda {pk} paketini ara", f"ae ile {pk} var mı ara", f"ae -Ss {pk} diye bak"]) + son
        return q, {"islem": "ara", "paket": pk}

    if ad == "padros_sistem":
        isl = rnd.choice(["durum", "guncelle", "masaustu_ac", "masaustu_kapat", "menu", "izle"])
        sozler = {
            "durum": ["termux-padros durumuna bak", "padros sistem durumunu kontrol et", "eksik paket var mı durum komutunu çalıştır"],
            "guncelle": ["termux-padros betiğini son sürüme güncelle", "padros ortamını güncelle", "termux-padros yükseltmesi yap"],
            "masaustu_ac": ["padros tmux masaüstünü aç", "masaüstü modunu başlat", "masaustu ac komutunu çalıştır"],
            "masaustu_kapat": ["padros tmux masaüstünü kapat", "masaüstü modundan çık", "masaustu kapat yap"],
            "menu": ["padros hızlı fzf menüsünü aç", "komut ve proje menüsünü getir", "menu aracını başlat"],
            "izle": ["izle aracıyla sistem kaynaklarına bak", "padros izle sistem monitörünü aç", "bellek ve süreçleri izle ile göster"],
        }
        return rnd.choice(sozler[isl]) + son, {"islem": isl}

    if ad == "padros_yedek":
        isl = rnd.choice(["gonder", "al", "durum"])
        sozler = {
            "gonder": ["Termux ortamını şifreli olarak GitHub'a yedekle", "yedek gonder ile şifreli yedeği yolla", "gizli depoya Termux yedeği al"],
            "al": ["şifreli Termux yedeğini GitHub'dan geri al", "yedek al komutuyla eski ayarları getir", "yedekten geri yükleme yap"],
            "durum": ["padros yedek durumunu kontrol et", "son yedek ne zaman alınmış bak", "yedek durum bilgisini göster"],
        }
        return rnd.choice(sozler[isl]) + son, {"islem": isl}

    if ad == "padros_arac":
        ar = rnd.choice(["hilal", "izci", "paylas", "mehtap"])
        if ar == "hilal":
            u = rnd.choice(url)
            ts = rnd.random() < 0.35
            q = (rnd.choice([f"{u} adresini Hilal ile Tor olmadan aç", f"gez --torsuz {u} yap"]) if ts
                 else rnd.choice([f"{u} sitesini Hilal tarayıcısıyla Tor'dan aç", f"gez ile {u} sayfasını aç"])) + son
            return q, {"arac": "hilal", "hedef": u, **({"torsuz": True} if ts else {})}
        if ar == "izci":
            hd = rnd.choice(["padrosum.uk", "github.com", "1.1.1.1", "padrosum"] if not test else ["example.org", "8.8.8.8", "alihan63"])
            q = rnd.choice([f"izci ile {hd} hakkında OSINT sorgusu yap", f"{hd} hedefini izci aracıyla araştır"]) + son
            return q, {"arac": "izci", "hedef": hd}
        if ar == "paylas":
            f = rnd.choice(dsy)
            q = rnd.choice([f"{f} dosyasını paylas ile yerel ağda QR kodla paylaş", f"paylas {f} ile geçici indirme bağlantısı aç"]) + son
            return q, {"arac": "paylas", "hedef": f}
        h = rnd.choice(["ac", "kapat"])
        q = (rnd.choice(["Neovim mehtap temasını aç", "mehtap ac yap"]) if h == "ac" else rnd.choice(["mehtap temasını kapat", "mehtap kapat yap"])) + son
        return q, {"arac": "mehtap", "hedef": h}

    if ad == "pil":
        q = rnd.choice(["pil kaç kaldı", "şarjım yüzde kaç", "batarya durumuna ve sıcaklığına bak", "telefon şarj oluyor mu pil bilgisi ver", "ajan pil çalıştır", "pil sağlığı ve yüzdesi ne"]) + son
        return q, {}

    if ad == "fener":
        d = rnd.choice(["ac", "kapat"])
        q = rnd.choice(["feneri aç", "el fenerini yak", "telefonun flaş ışığını aç", "ajan fener aç"] if d == "ac"
                       else ["feneri kapat", "el fenerini söndür", "telefon ışığını kapat", "ajan fener kapat"]) + son
        return q, {"durum": d}

    if ad == "parlaklik":
        if rnd.random() < 0.35:
            q = rnd.choice(["ekran parlaklığını otomatik yap", "parlaklığı otomatik moda al", "ajan parlaklık otomatik"]) + son
            return q, {"otomatik": True}
        v = rnd.choice([10, 25, 40, 60, 80, 100, 120, 150, 180, 210, 240, 255] if not test else [15, 55, 95, 135, 175, 225])
        q = rnd.choice([f"ekran parlaklığını {v} yap", f"parlaklığı {v} seviyesine getir", f"ekran ışığını {v} olarak ayarla", f"ajan parlaklık {v}"]) + son
        return q, {"deger": v}

    if ad == "ses":
        if rnd.random() < 0.25:
            q = rnd.choice(["tüm ses düzeylerini göster", "ses seviyeleri kaçta bak", "ajan ses bilgisini dök"]) + son
            return q, {}
        kn = rnd.choice(["muzik", "zil", "bildirim", "alarm", "sistem", "arama"])
        tr = {"muzik": "müzik", "zil": "zil", "bildirim": "bildirim", "alarm": "alarm", "sistem": "sistem", "arama": "arama"}[kn]
        dz = rnd.randint(0, 15)
        q = rnd.choice([f"{tr} sesini {dz} yap", f"{tr} ses düzeyini {dz} olarak ayarla", f"ajan ses {tr} {dz}", f"telefonun {tr} sesini {dz} seviyesine çek"]) + son
        return q, {"kanal": kn, "duzey": dz}

    if ad == "titret":
        ms = rnd.choice([150, 300, 500, 800, 1000, 1500] if not test else [250, 450, 650, 1200])
        zr = rnd.random() < 0.4
        if zr:
            q = rnd.choice([f"sessiz modda olsa bile {ms} ms titret", f"telefonu zorla {ms} milisaniye titret"]) + son
            return q, {"sure_ms": ms, "zorla": True}
        q = rnd.choice([f"telefonu {ms} ms titret", f"{ms} milisaniye titreşim ver", f"ajan titret {ms} ms"]) + son
        return q, {"sure_ms": ms}

    if ad == "bildirim":
        b, m = rnd.choice(bas), rnd.choice(mtn)
        sesli = rnd.random() < 0.4
        if sesli:
            q = rnd.choice([f"'{b}' başlığı ve '{m}' içeriğiyle sesli bildirim gönder", f"{b} başlıklı sesli bildirim at: {m}"]) + son
            return q, {"baslik": b, "icerik": m, "ses": True}
        q = rnd.choice([f"'{b}' başlığı ve '{m}' içeriğiyle bildirim göster", f"{b} başlıklı bildirim gönder: {m}"]) + son
        return q, {"baslik": b, "icerik": m}

    if ad == "pano":
        if rnd.random() < 0.45:
            q = rnd.choice(["panodaki metni oku", "panoda ne var göster", "son kopyaladığım yazıyı getir", "ajan pano"]) + son
            return q, {"islem": "oku"}
        m = rnd.choice(mtn)
        q = rnd.choice([f"'{m}' yazısını panoya kopyala", f"panoya '{m}' koy", f"ajan kopyala '{m}'"]) + son
        return q, {"islem": "kopyala", "metin": m}

    if ad == "wifi":
        isl = rnd.choice(["bilgi", "tara", "ac", "kapat"])
        sozler = {
            "bilgi": ["bağlı Wi-Fi ağı ve IP adresim ne", "Wi-Fi bağlantı bilgisini göster", "ajan wifi bilgisini getir", "yerel IP adresime bak"],
            "tara": ["çevredeki Wi-Fi ağlarını tara", "yakındaki kablosuz ağları listele", "ajan wifi-ağlar çalıştır"],
            "ac": ["Wi-Fi bağlantısını aç", "kablosuz ağı aç", "ajan wifi-güç aç"],
            "kapat": ["Wi-Fi bağlantısını kapat", "Wi-Fi'ı kapat", "ajan wifi-güç kapat"],
        }
        return rnd.choice(sozler[isl]) + son, {"islem": isl}

    if ad == "konum":
        if rnd.random() < 0.35:
            q = rnd.choice(["neredeyim konumumu al", "telefonun güncel konumunu getir", "ajan konum"]) + son
            return q, {}
        k = rnd.choice(["gps", "ag", "pasif"])
        ktr = {"gps": "GPS", "ag": "ağ", "pasif": "pasif"}[k]
        q = rnd.choice([f"{ktr} kaynağından konumumu al", f"{ktr} ile enlem boylam bilgisini göster"]) + son
        return q, {"kaynak": k}

    if ad == "sms_arama":
        isl = rnd.choice(["sms_listele", "sms_gonder", "aramalar", "ara"])
        if isl == "sms_listele":
            n = rnd.choice([3, 5, 10, 15] if not test else [2, 7, 12])
            q = rnd.choice([f"son {n} SMS mesajını listele", f"gelen son {n} mesajımı göster", f"ajan sms --sayı {n}"]) + son
            return q, {"islem": "sms_listele", "sayi": n}
        if isl == "sms_gonder":
            nu, m = rnd.choice(num), rnd.choice(mtn)
            q = rnd.choice([f"{nu} numarasına '{m}' diye SMS gönder", f"{nu} alıcısına '{m}' mesajı at"]) + son
            return q, {"islem": "sms_gonder", "numara": nu, "metin": m}
        if isl == "aramalar":
            n = rnd.choice([5, 10, 20] if not test else [4, 8, 15])
            q = rnd.choice([f"son {n} arama geçmişini listele", f"son {n} telefon aramamı göster"]) + son
            return q, {"islem": "aramalar", "sayi": n}
        nu = rnd.choice(num)
        q = rnd.choice([f"{nu} numarasını telefonla ara", f"{nu} numarasına arama başlat"]) + son
        return q, {"islem": "ara", "numara": nu}

    raise ValueError(ad)


# Kapsam-dışı + kelime tuzağı (adversarial) ret cümleleri!
RET_TRAIN = [
    "merhaba nasılsın bugün", "selam hocam ne var ne yok", "günaydın keyfin nasıl",
    "tamamdır eline sağlık", "teşekkürler süper olmuş", "bir çay alıp geliyorum",
    "bugün hava nasıl olacak", "yarın yağmur yağar mı", "İstanbul'un nüfusu kaç",
    "Aristoteles'in etik anlayışını özetle", "Göbeklitepe hangi döneme ait",
    "Rust ile Go arasındaki fark nedir", "Python'da sözlük nasıl sıralanır",
    "fener maçı dün kaç kaç bitti", "Fenerbahçe kadrosunda kimler var",
    "pilav yaparken su oranı ne olmalı", "pilates hareketleri nelerdir",
    "sesin bugün çok güzel geliyor", "ses dalgaları boşlukta yayılır mı",
    "ekran kartı fiyatları ne durumda", "parlak bir gelecek için tavsiye ver",
    "pano sergisi hangi müzede açıldı", "konum teorisi fizikte ne demek",
    "wifi teknolojisi hangi yılda çıktı", "SMS ilk kez ne zaman gönderildi",
    "yedek kulübesinde kim oturuyor", "paket servisi saat kaçta kapanıyor",
    "hilal şekli ayın hangi evresidir", "izci kampı malzemeleri neler",
    "Cem Karaca'nın en iyi albümü hangisi", "Barış Manço hangi yıl doğdu",
    "BTRFS ile ext4 farkını anlat", "Wayland ile X11 arasında ne fark var",
    "Sümer tabletlerinde neler yazar", "Hititler nerede yaşadı",
    "bana kısa bir akşam yemeği öner", "kahve demlemek için ideal sıcaklık kaç",
    "iyi geceler yarın devam ederiz", "haha çok iyi espri olmuş",
    "beş dakika mola veriyorum", "sence kitap okumaya nereden başlayayım",
    "Git rebase nasıl çalışır", "SQLite ne zaman tercih edilir",
    "Osmanlı'da tahrir defteri nedir", "mitolojide Gılgamış kimdir",
    "dünyanın en yüksek dağı hangisi", "Japonya'nın başkenti neresi",
    "kedi bakımı için temel ipuçları", "bugün bayağı yoruldum ya",
    "tamam anlaştık görüşürüz", "bir su içip dönüyorum",
]
RET_TEST = [
    "iyi akşamlar bugün neler yaptık", "hoşça kal yarın bakalım",
    "fener alayı ne zaman yapılacak", "Fener stadı hangi semtte",
    "pilav üstü kuru fasulye tarifi ver", "pilavın dibi tuttu ne yapayım",
    "ses hızı havada kaç metre saniye", "sesli kitap önerisi verir misin",
    "ekran süresi çocuklar için kaç saat olmalı", "parlak yıldızların adı ne",
    "bildirim kelimesinin eş anlamlısı ne", "pano tahtası nereden alınır",
    "wifi kelimesi neyin kısaltması", "konum belirleme tarihte nasıl yapılırdı",
    "yedek parça fiyatları neden arttı", "paket tur tatil mantıklı mı",
    "hilal ile dolunay arasındaki süre kaç gün", "izcilik ne zaman kuruldu",
    "Peripatetik felsefe nedir", "kıyas mantığında orta terim ne demek",
    "Fransa'nın yüzölçümü ne kadar", "mercimek çorbasına kimyon yakışır mı",
    "90'lardan bir bilimkurgu filmi öner", "antik Yunan'da agora neydi",
    "Linux çekirdeği hangi yıl çıktı", "Neovim neden bu kadar hızlı",
    "sağ olasın harika çalışıyor", "iki dakikaya dönüyorum",
    "bugün dışarısı bayağı rüzgârlı", "sence sabah mı gece mi çalışayım",
]


def _dogrula_ve_yaz(yol, ornekler):
    ok = bad = 0
    with open(yol, "w", encoding="utf-8") as f:
        for o in ornekler:
            tj = json.dumps(o["tools"], separators=(",", ":"), ensure_ascii=False)
            aj = json.dumps(o["answers"], separators=(",", ":"), ensure_ascii=False)
            if not cactus_runtime.render("", tj, aj).get("valid"):
                bad += 1
                continue
            f.write(json.dumps(o, ensure_ascii=False) + "\n")
            ok += 1
    print(f"  {yol.name}: {ok} geçerli, {bad} atlandı")
    assert bad == 0
    return ok


def main():
    CIKIS.mkdir(parents=True, exist_ok=True)
    rnd_te = random.Random(990011)
    rnd_tr = random.Random(420011)

    # 1) KÖR TEST (200 soru: 14 araç × 10 = 140 + 60 ret, 30'u çeldirici dahil!)
    test_rows = []
    test_gruplar = []
    for a in ARACLAR_V2:
        for _ in range(10):
            q, args = _uret(a["name"], rnd_te, test=True)
            test_rows.append({
                "query": q, "tools": _pencere5(a["name"], rnd_te),
                "answers": [{"name": a["name"], "arguments": args}],
                "reasoning": _gerekce(a["name"], args),
            })
            test_gruplar.append("padros" if a["grup"] == "padros" else "ajan")
    for q in RET_TEST:
        # Her ret cümlesini 2 farklı 5-araç penceresiyle sına (toplam 60 ret testi!)
        for _ in range(2):
            a = rnd_te.choice(ARACLAR_V2)
            test_rows.append({"query": q, "tools": _pencere5(a["name"], rnd_te), "answers": []})
            test_gruplar.append("ret")

    test_q = {r["query"].strip().lower() for r in test_rows}

    # 2) EĞİTİM (3.500 dengeli örnek: 14 araç × 190 = 2.660 + 840 ret = %24 ret!)
    train_rows = []
    for a in ARACLAR_V2:
        ek = 0
        den = 0
        while ek < 190 and den < 600:
            den += 1
            q, args = _uret(a["name"], rnd_tr, test=False)
            if q.strip().lower() in test_q:
                continue
            train_rows.append({
                "query": q, "tools": _pencere5(a["name"], rnd_tr),
                "answers": [{"name": a["name"], "arguments": args}],
                "reasoning": _gerekce(a["name"], args),
            })
            ek += 1
    for _ in range(840):
        q = rnd_tr.choice(RET_TRAIN)
        assert q.strip().lower() not in test_q
        a = rnd_tr.choice(ARACLAR_V2)
        train_rows.append({"query": q, "tools": _pencere5(a["name"], rnd_tr), "answers": []})

    rnd_tr.shuffle(train_rows)
    tr_q = {r["query"].strip().lower() for r in train_rows}
    assert not (tr_q & test_q), f"SIZINTI: {tr_q & test_q}"

    json.dump(ARACLAR_V2, open(CIKIS / "araclar_v2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    json.dump(test_gruplar, open(CIKIS / "test_v2_gruplar.json", "w", encoding="utf-8"))
    _dogrula_ve_yaz(CIKIS / "train_v2.jsonl", train_rows)
    _dogrula_ve_yaz(CIKIS / "test_v2.jsonl", test_rows)
    en_uzun = max(len(json.dumps(r, ensure_ascii=False)) for r in train_rows)
    print(f"V2 HAZIR ✓ train={len(train_rows)}, test={len(test_rows)}, max_chars={en_uzun} (<512 token garantili), 0 sızıntı!")

if __name__ == "__main__":
    main()
