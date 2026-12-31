#!/usr/bin/env python3
"""Cactus Needle 3 kör test kıyaslayıcısı (base vs fine-tuned .cact).
Kullanım:
  python olc_needle.py [weights.cact]   # argüman yoksa taban needle3.cact ölçülür
"""
import collections, json, os, sys, time
os.environ["CACTUS_TELEMETRY"] = "0"
import cactus

VERI = "/home/padrosum/Projects/padros-needle/veri"


def _norm(v):
    if isinstance(v, dict):
        return {k: _norm(x) for k, x in sorted(v.items()) if x is not None}
    if isinstance(v, list):
        return [_norm(x) for x in v]
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str):
        return v.strip()
    return v


def _cagri_esles(pred_calls, gold_calls):
    if not gold_calls:
        return (len(pred_calls) == 0), (len(pred_calls) == 0)
    if not pred_calls:
        return False, False
    p0, g0 = pred_calls[0], gold_calls[0]
    ad_ok = p0.get("name") == g0.get("name")
    arg_ok = ad_ok and (_norm(p0.get("arguments", {})) == _norm(g0.get("arguments", {})))
    return ad_ok, arg_ok


def main():
    weights = sys.argv[1] if len(sys.argv) > 1 else None
    etiket = os.path.basename(weights) if weights else "BASE needle3.cact"
    satirlar = [json.loads(l) for l in open(f"{VERI}/test_needle.jsonl", encoding="utf-8")]
    gruplar = json.load(open(f"{VERI}/test_gruplar.json", encoding="utf-8"))

    sonuc = collections.defaultdict(lambda: [0, 0, 0])  # [ad_ok, tam_ok, top]
    hatalar = []
    t0 = time.time()
    tps_list = []
    peak_ram = 0.0

    for i, (o, grp) in enumerate(zip(satirlar, gruplar)):
        ag = cactus.Cactus(tools=o["tools"], weights=weights, auto_date=False, stateless=True)
        r = ag.complete(o["query"], max_new_tokens=256)
        # Not: base model bazen düşük güvende suppressed_calls'a atıyor;
        # gerçek kullanım gibi function_calls üzerinden ölçüyoruz, suppressed ayrı not edilir.
        calls = r.get("function_calls") or []
        ad_ok, tam_ok = _cagri_esles(calls, o["answers"])
        sonuc[grp][0] += int(ad_ok)
        sonuc[grp][1] += int(tam_ok)
        sonuc[grp][2] += 1
        sonuc["TOPLAM"][0] += int(ad_ok)
        sonuc["TOPLAM"][1] += int(tam_ok)
        sonuc["TOPLAM"][2] += 1
        if r.get("decode_tps"):
            tps_list.append(r["decode_tps"])
        if r.get("peak_ram_mb"):
            peak_ram = max(peak_ram, r["peak_ram_mb"])
        if not tam_ok and len(hatalar) < 12:
            hatalar.append({
                "grp": grp, "q": o["query"][:70],
                "gold": o["answers"], "pred": calls,
                "supp": r.get("suppressed_calls") or [],
            })

    dt = time.time() - t0
    ort_tps = sum(tps_list) / max(1, len(tps_list))
    print(f"\n=== {etiket} ({len(satirlar)} kör soru, {dt:.1f} sn, ort {1000*dt/len(satirlar):.0f} ms, decode {ort_tps:.0f} tok/s, peak {peak_ram:.1f} MB) ===")
    for k in ("termux_kor", "termux_genel", "ret", "tr_agent", "TOPLAM"):
        if k in sonuc:
            a, t, n = sonuc[k]
            print(f"  {k:14s}: araç_adı {a:3d}/{n:3d} (%{100*a/n:5.1f})  |  tam_eşleşme {t:3d}/{n:3d} (%{100*t/n:5.1f})")
    print("  Örnek hatalar (ilk 6):")
    for h in hatalar[:6]:
        print(f"    [{h['grp']}] {h['q']} | gold={h['gold']} | pred={h['pred']} | supp={h['supp']}")

if __name__ == "__main__":
    main()
