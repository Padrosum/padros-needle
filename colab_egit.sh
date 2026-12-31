#!/usr/bin/env bash
# Kernel-keepalive korumalı Needle 3 Colab GPU eğitimi
set -euo pipefail
KOK="/home/padrosum/Projects/padros-needle"
S="padros-needle-v2"
TMP="/tmp/padros-needle-xfer"
cd "$KOK"

rm -rf "$TMP" && mkdir -p "$TMP/down"
tar czf "$TMP/veri.tgz" -C veri train_needle_12k.jsonl train_needle_5k.jsonl

colab new -s "$S" --gpu A100 || colab new -s "$S" --gpu L4 || colab new -s "$S" --gpu T4
trap 'echo "Oturum kapatılıyor: $S"; colab stop -s "$S" || true; rm -rf "$TMP"' EXIT

colab upload -s "$S" "$TMP/veri.tgz" /content/veri.tgz
echo "=== NEEDLE 3 EĞİTİMİ BAŞLATILIYOR ==="
colab exec -s "$S" -f colab_needle_baslat.py --timeout 600

echo "=== İLERLEME + KERNEL KEEPALIVE İZLENİYOR ==="
bitti=""
for i in $(seq 1 120); do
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

colab download -s "$S" /content/pn/egit.log "$KOK/egit.log" || true
if [ "$bitti" != "OK" ]; then
  echo "EĞİTİM BAŞARISIZ VEYA ZAMAN AŞIMI ($bitti)"
  tail -n 40 "$KOK/egit.log" || true
  exit 1
fi

echo "=== MODEL İNDİRİLİYOR ==="
mkdir -p "$KOK/cikti"
colab download -s "$S" /content/padros-termux.parts "$TMP/down/parts"
colab download -s "$S" /content/padros-termux.sha256 "$TMP/down/sha256"
while read -r b; do
  [ -z "$b" ] && continue
  colab download -s "$S" "/content/$b" "$TMP/down/$b"
done < "$TMP/down/parts"

cat "$TMP"/down/padros-termux.part.* > "$KOK/cikti/padros-termux.tgz"
BEK="$(tr -d '[:space:]' < "$TMP/down/sha256")"
GER="$(sha256sum "$KOK/cikti/padros-termux.tgz" | awk '{print $1}')"
if [ "$BEK" != "$GER" ]; then
  echo "HATA: SHA256 uyuşmadı ($GER != $BEK)" >&2
  exit 1
fi
echo "SHA256 DOĞRULANDI: $GER"
tar xzf "$KOK/cikti/padros-termux.tgz" -C "$KOK/cikti"
ls -lh "$KOK/cikti/padros-termux.cact"
echo "=== EĞİTİM SONU ÖZETİ ==="
tail -n 15 "$KOK/egit.log" || true
echo "=== TUNED A/B ÖLÇÜM ==="
"$KOK/.venv/bin/python" "$KOK/olc_needle.py" "$KOK/cikti/padros-termux.cact"
