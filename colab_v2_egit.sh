#!/usr/bin/env bash
set -euo pipefail
KOK="/home/padrosum/Projects/padros-needle"
S="padros-needle-v2"
TMP="/tmp/padros-needle-v2-xfer"
cd "$KOK"

rm -rf "$TMP" && mkdir -p "$TMP/down"
tar czf "$TMP/veri_v2.tgz" -C veri_v2 train_v2.jsonl

colab new -s "$S" --gpu A100 || colab new -s "$S" --gpu L4 || colab new -s "$S" --gpu T4
trap 'echo "Oturum kapatılıyor: $S"; colab stop -s "$S" || true; rm -rf "$TMP"' EXIT

colab upload -s "$S" "$TMP/veri_v2.tgz" /content/veri_v2.tgz
echo "=== NEEDLE 3 V2 EĞİTİMİ BAŞLATILIYOR ==="
colab exec -s "$S" -f colab_v2_baslat.py --timeout 600

echo "=== İLERLEME + KERNEL KEEPALIVE İZLENİYOR ==="
bitti=""
for i in $(seq 1 150); do
  sleep 30
  out="$(timeout 45 colab exec -s "$S" -f colab_ping.py --timeout 25 2>&1 || true)"
  echo "--- tur $i ($(date +%H:%M:%S)) ---"
  echo "$out" | tail -n 4
  if grep -q "^PING_BITTI=OK" <<<"$out"; then
    bitti="OK"
    break
  elif grep -q "^PING_BITTI=.*HATA" <<<"$out"; then
    bitti="HATA"
    break
  fi
done

colab download -s "$S" /content/pn/egit.log "$KOK/egit_v2.log" || true
if [ "$bitti" != "OK" ]; then
  echo "EĞİTİM BAŞARISIZ VEYA ZAMAN AŞIMI ($bitti)"
  tail -n 40 "$KOK/egit_v2.log" || true
  exit 1
fi

echo "=== V2 MODEL İNDİRİLİYOR ==="
mkdir -p "$KOK/cikti_v2"
colab download -s "$S" /content/padros-termux-v2.parts "$TMP/down/parts"
colab download -s "$S" /content/padros-termux-v2.sha256 "$TMP/down/sha256"
while read -r b; do
  [ -z "$b" ] && continue
  colab download -s "$S" "/content/$b" "$TMP/down/$b"
done < "$TMP/down/parts"

cat "$TMP"/down/padros-termux-v2.part.* > "$KOK/cikti_v2/padros-termux-v2.tgz"
BEK="$(tr -d '[:space:]' < "$TMP/down/sha256")"
GER="$(sha256sum "$KOK/cikti_v2/padros-termux-v2.tgz" | awk '{print $1}')"
if [ "$BEK" != "$GER" ]; then
  echo "HATA: SHA256 uyuşmadı ($GER != $BEK)" >&2
  exit 1
fi
echo "SHA256 DOĞRULANDI: $GER"
tar xzf "$KOK/cikti_v2/padros-termux-v2.tgz" -C "$KOK/cikti_v2"
ls -lh "$KOK/cikti_v2/padros-termux-v2.cact"
echo "=== EĞİTİM SONU ÖZETİ ==="
tail -n 15 "$KOK/egit_v2.log" || true
echo "=== V2 KÖR A/B ÖLÇÜM ==="
"$KOK/.venv/bin/python" "$KOK/olc_v2.py" "$KOK/cikti_v2/padros-termux-v2.cact"
