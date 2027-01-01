# Padros Needle

Padros Termux (`termux-padros`, `ajan` ve `ae`) için [Cactus Needle 3](https://huggingface.co/Cactus-Compute/needle3) (121M, Apache-2.0) tabanlı yerel Türkçe araç çağırma modeli ve Galaxy S25 (`android-arm64`) çalıştırıcısı.

- **Kaggle Models:** [alihankaraku/padros-needle-termux](https://www.kaggle.com/models/alihankaraku/padros-needle-termux) (`Other/v2-w4a8` + `Jax/v2-lora`)
- **Veri seti:** [Padrosum/tr-termux-api-100m](https://github.com/Padrosum/tr-termux-api-100m)
- **Termux entegrasyonu:** [Padrosum/termux-padros](https://github.com/Padrosum/termux-padros)

> **Güvenlik uyarısı:** Model küçüktür ve sık yanılabilir (özellikle kapsam dışı cümlelerde kelime benzerliğine kapılarak yanlış araç önerebilir). **Onay ve doğrulama katmanı olmadan doğrudan sistem komutu çalıştırmak için kullanmayın.**

## Sürüm v0.2.0 (31 Aralık 2026)

14 çekirdek araca (`ae_paket`, `padros_sistem`, `padros_yedek`, `padros_arac` + 10 temel `ajan` telefon komutu), 5'li araç penceresi uyumuna ve %24 çeldiricili kapsam-dışı ret verisine odaklanan LoRA ince ayarı (`r=32, a=64`, 3 tur, `max_len=512`).

| Test grubu (200 kör soru) | Taban `needle3.cact` (ad / tam) | `padros-termux-v2.cact` (ad / tam) |
|---|---|---|
| `ajan` (10 temel komut, 100 soru) | %18,0 / %8,0 | **%80,0 / %60,0** |
| `padros` (`ae` + `termux-padros`, 40 soru) | %0,0 / %0,0 | **%40,0 / %17,5** |
| `ret` (60 soru, 30'u kelime tuzaklı) | %98,3 | **%43,3** |
| **TOPLAM (200 soru)** | %38,5 / %33,5 | **%61,0 / %46,5** |

- Boyut: `padros-termux-v2.cact` **63,44 MB** (W4A8, 20 katman) + yerel `android-arm64/cactus` **1,8 MB**
- Hız ve bellek (CPU): **233 tok/s** decode, tepe **177,8 MB RAM**

## Termux (Galaxy S25 / arm64) kurulumu

Release sayfasından `padros-needle-v2-android-arm64.tar.gz` paketini indirip açın:

```bash
gh release download v0.2.0 -R Padrosum/padros-needle -p padros-needle-v2-android-arm64.tar.gz
tar xzf padros-needle-v2-android-arm64.tar.gz
cd padros-needle-v2-android-arm64
./padros-zeka-v2 "pil kaç kaldı"
./padros-zeka-v2 --calistir "feneri aç"
```

## SHA-256

```
e819fd1ced23bcc79f2dc732cc1c1afea959873c506dab9ec32420b8ed4495fd  padros-termux-v2.tgz
d4178ba1b58cc11d3807146777013ae1e842fc4b28fabbb68eea9cd1f06263fa  padros-termux-v2.cact
18576d9b627f87d550d51072ca47c7fd1c0e23a96840150a18a4a40cfc63f60d  padros_v2_lora.safetensors
```

## Lisans

Bu depo (eğitim/ölçüm betikleri, `veri_v2/`, sarmalayıcılar ve `v0.2.0` model ağırlıkları) **Apache License 2.0** lisanslıdır (`LICENSE`). Taban model (`Cactus-Compute/needle3`) ve Cactus çalışma zamanı da Apache-2.0 lisanslıdır; atıf ve değişiklik ayrıntıları için `NOTICE` dosyasına bakın.

## Destek ol

**Geliştiriciye destek ol:** [buymeacoffee.com/padrosum](https://buymeacoffee.com/padrosum)
