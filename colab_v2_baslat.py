"""Padros Needle v2 Colab GPU LoRA ince ayar (14 araç, 3.500 örnek, max_len=512, 3 tur)."""
import os, subprocess, tarfile

os.makedirs("/content/pn", exist_ok=True)
with tarfile.open("/content/veri_v2.tgz") as t:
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

BATCH = 32 if any(k in gpu for k in ("A100", "H100")) else 16
print(f"V2 PLAN: train_v2.jsonl (3500) | batch={BATCH} | max_len=512 | epochs=3 | lora r=32/a=64", flush=True)

runner = f"""#!/usr/bin/env bash
set -uo pipefail
export CACTUS_TELEMETRY=0
cd /content/pn
cactus finetune train_v2.jsonl \\
  --epochs 3 \\
  --lora-rank 32 \\
  --lora-alpha 64 \\
  --lr 2e-4 \\
  --batch-size {BATCH} \\
  --max-len 512 \\
  --val-split 0.01 \\
  --checkpoint-dir checkpoints \\
  --out checkpoints/padros_v2_lora.safetensors > /content/pn/egit.log 2>&1
rc=$?
echo "FINETUNE_KOD: $rc" >> /content/pn/egit.log
if [ "$rc" -eq 0 ]; then
  cactus build checkpoints/needle3.safetensors \\
    --lora checkpoints/padros_v2_lora.safetensors \\
    --out /content/pn/padros-termux-v2.cact >> /content/pn/egit.log 2>&1
  rc2=$?
  echo "BUILD_KOD: $rc2" >> /content/pn/egit.log
  if [ "$rc2" -eq 0 ]; then
    tar czf /content/padros-termux-v2.tgz -C /content/pn padros-termux-v2.cact checkpoints/padros_v2_lora.safetensors egit.log
    sha256sum /content/padros-termux-v2.tgz | awk '{{print $1}}' > /content/padros-termux-v2.sha256
    rm -f /content/padros-termux-v2.part.*
    split -b 30M -d -a 3 /content/padros-termux-v2.tgz /content/padros-termux-v2.part.
    ls -1 /content/padros-termux-v2.part.* | xargs -n1 basename > /content/padros-termux-v2.parts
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
print("NEEDLE_V2_BASLADI", flush=True)
