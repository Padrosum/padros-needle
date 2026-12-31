#!/usr/bin/env python3
"""Padros Needle v2 kör sınav ölçücü (200 soru: 40 padros/ae + 100 ajan + 60 ret)."""
import collections, json, os, sys, time
os.environ["CACTUS_TELEMETRY"] = "0"
import cactus

VERI = "/home/padrosum/Projects/padros-needle/veri_v2"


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


def _esles(pred, gold):
    if not gold:
        return (len(pred) == 0), (len(pred) == 0)
    if not pred:
        return False, False
    ad_ok = pred[0].get("name") == gold[0].get("name")
    tam_ok = ad_ok and (_norm(pred[0].get("arguments", {})) == _norm(gold[0].get("arguments", {})))
    return ad_ok, tam_ok


def main():
    weights = sys.argv[1] if len(sys.argv) > 1 else None
    etiket = os.path.basename(weights) if weights else "BASE needle3.cact"
    rows = [json.loads(l) for l in open(f"{VERI}/test_v2.jsonl", encoding="utf-8")]
    gruplar = json.load(open(f"{VERI}/test_v2_gruplar.json", encoding="utf-8"))
    st = collections.defaultdict(lambda: [0, 0, 0])
    hatalar = []
    t0 = time.time(); tps = []; ram = 0.0
    for o, grp in zip(rows, gruplar):
        ag = cactus.Cactus(tools=o["tools"], weights=weights, auto_date=False, stateless=True)
        r = ag.complete(o["query"], max_new_tokens=192)
        calls = r.get("function_calls") or []
        ad_ok, tam_ok = _esles(calls, o["answers"])
        for k in (grp, "TOPLAM"):
            st[k][0] += int(ad_ok); st[k][1] += int(tam_ok); st[k][2] += 1
        if r.get("decode_tps"): tps.append(r["decode_tps"])
        if r.get("peak_ram_mb"): ram = max(ram, r["peak_ram_mb"])
        if not tam_ok and len(hatalar) < 10:
            hatalar.append((grp, o["query"][:65], o["answers"], calls))
    dt = time.time() - t0
    print(f"\n=== {etiket} ({len(rows)} soru, {dt:.1f} sn, ort {1000*dt/len(rows):.0f} ms, decode {sum(tps)/max(1,len(tps)):.0f} tok/s, peak {ram:.1f} MB) ===")
    for k in ("padros", "ajan", "ret", "TOPLAM"):
        a, t, n = st[k]
        print(f"  {k:8s}: araç_adı {a:3d}/{n:3d} (%{100*a/n:5.1f})  |  tam_eşleşme {t:3d}/{n:3d} (%{100*t/n:5.1f})")
    if hatalar:
        print("  Örnek hatalar:")
        for grp, q, g, p in hatalar[:6]:
            print(f"    [{grp}] {q} | gold={g} | pred={p}")

if __name__ == "__main__":
    main()
