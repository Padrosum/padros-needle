"""Colab GPU'da Cactus Needle 3 LoRA ince ayar + .cact derleme (A100 12k/batch32 veya T4 5k/seq512)."""
import os, subprocess, tarfile

os.makedirs("/content/pn", exist_ok=True)
with tarfile.open("/content/veri.tgz") as t:
    t.extractall("/content/pn", filter="data")

gpu = subprocess.check_output("nvidia-smi --query-gpu=name,memory.total --format=csv,noheader", shell=True, text=True).strip()
print("GPU:", gpu, flush=True)
subprocess.check_call("pip install -q --no-deps cactus-compute", shell=True)
subprocess.check_call("pip install -q pydantic huggingface-hub certifi safetensors sentencepiece optax whisper-normalizer soxr", shell=True)

test_cmd = "python3 -c 'import jax, flax, flax.core.tracers as t; print(\"JAX\", jax.__version__, \"FLAX\", flax.__version__, \"DEV\", jax.devices()); t.current_trace(); print(\"TRACER_OK\")'"
if subprocess.call(test_cmd, shell=True) != 0:
    subprocess.check_call("pip install -q -U flax", shell=True)
    if subprocess.call(test_cmd, shell=True) != 0:
        subprocess.check_call(
            "python3 -c \"import flax.core.tracers as t, pathlib; p=pathlib.Path(t.__file__); s=p.read_text(); "
            "p.write_text(s.replace('jax.core.get_opaque_trace_state', 'jax.extend.core.get_opaque_trace_state'))\"",
            shell=True,
        )
        subprocess.check_call(test_cmd, shell=True)

if any(k in gpu for k in ("A100", "H100", "L4")):
    VERI_DOSYA = "train_needle_12k.jsonl"
    BATCH = 32 if ("A100" in gpu or "H100" in gpu) else 16
    MAXLEN = 1024
    EPOCHS = 2
else:
    VERI_DOSYA = "train_needle_5k.jsonl"
    BATCH = 10
    MAXLEN = 512
    EPOCHS = 2

print(f"PLAN: {VERI_DOSYA} | batch={BATCH} | max_len={MAXLEN} | epochs={EPOCHS}", flush=True)

runner = f"""#!/usr/bin/env bash
set -uo pipefail
export CACTUS_TELEMETRY=0
cd /content/pn
cactus finetune {VERI_DOSYA} \\
  --epochs {EPOCHS} \\
  --lora-rank 32 \\
  --lora-alpha 64 \\
  --lr 2e-4 \\
  --batch-size {BATCH} \\
  --max-len {MAXLEN} \\
  --val-split 0.01 \\
  --checkpoint-dir checkpoints \\
  --out checkpoints/padros_lora.safetensors > /content/pn/egit.log 2>&1
rc=$?
echo "FINETUNE_KOD: $rc" >> /content/pn/egit.log
if [ "$rc" -eq 0 ]; then
  cactus build checkpoints/needle3.safetensors \\
    --lora checkpoints/padros_lora.safetensors \\
    --out /content/pn/padros-termux.cact >> /content/pn/egit.log 2>&1
  rc2=$?
  echo "BUILD_KOD: $rc2" >> /content/pn/egit.log
  if [ "$rc2" -eq 0 ]; then
    tar czf /content/padros-termux.tgz -C /content/pn padros-termux.cact checkpoints/padros_lora.safetensors egit.log
    sha256sum /content/padros-termux.tgz | awk '{{print $1}}' > /content/padros-termux.sha256
    rm -f /content/padros-termux.part.*
    split -b 30M -d -a 3 /content/padros-termux.tgz /content/padros-termux.part.
    ls -1 /content/padros-termux.part.* | xargs -n1 basename > /content/padros-termux.parts
    echo "OK" > /content/pn/BITTI
  else
    echo "BUILD_HATA:$rc2" > /content/pn/BITTI
  fi
else
  echo "FINETUNE_HATA:$rc" > /content/pn/BITTI
fi
"""
open("/content/pn/kos.sh", "w").write(runner)
os.chmod("/content/pn/kos.sh", 0o755)
subprocess.Popen(["bash", "/content/pn/kos.sh"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("NEEDLE_ARKA_PLAN_BASLADI", flush=True)
