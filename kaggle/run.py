"""Kaggle GPU job: build llama.cpp, fetch models, run harness arms, write reports.

The job (kaggle/job.json) is embedded by kaggle/push.sh (script kernels upload only the code file). Output goes to /kaggle/working/reports.
Same code and same GGUF hashes as the local runs (harness/models.yaml); only the GPU differs, so
every comparison must be made between arms run in the same job.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
JOB = json.loads("""__JOB__""")  # push.sh replaces __JOB__ with job.json
WORK = Path("/kaggle/working")
SRC = Path("/tmp/vaad")
LLAMA = Path("/tmp/llama.cpp")
MODELS = Path("/tmp/models")
OUT = WORK / "reports"
MODEL_SPECS = {
    "qwen": ("qwen3.5-4b", "unsloth/Qwen3.5-4B-GGUF", "Qwen3.5-4B-Q4_K_M.gguf", ["--no-think"],
             "00fe7986ff5f6b463e62455821146049db6f9313603938a70800d1fb69ef11a4"),
    "qwen9": (
        "qwen3.5-9b",
        "unsloth/Qwen3.5-9B-GGUF",
        "Qwen3.5-9B-Q4_K_M.gguf",
        ["--no-think"],
        "",  # hash not known in advance; the job records it
    ),
    "granite": ("granite-4.0-micro", "ibm-granite/granite-4.0-micro-GGUF",
                "granite-4.0-micro-Q4_K_M.gguf", [],
                "97c417dcc0534b0737c74016fb2af083cb17c3b51eaac621192d23961b7024eb"),
    "ministral": ("ministral-3-3b", "mistralai/Ministral-3-3B-Instruct-2512-GGUF",
                  "Ministral-3-3B-Instruct-2512-Q4_K_M.gguf", [],
                  "9ed150d4367e68df0ac8e1540f6ddc65b42d0ee26378329d1ecbca60f93fc5f8"),
}  # fmt: skip


def sh(cmd: str, **kw: object) -> subprocess.CompletedProcess[str]:
    print(f"$ {cmd}", flush=True)
    return subprocess.run(cmd, shell=True, check=True, text=True, **kw)  # type: ignore[call-overload]


def wait_http(url: str, seconds: int) -> None:
    import urllib.request

    end = time.time() + seconds
    while time.time() < end:
        try:
            urllib.request.urlopen(url, timeout=3)
            return
        except Exception:
            time.sleep(2)
    raise TimeoutError(url)


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 24), b""):
            h.update(block)
    return h.hexdigest()


def setup() -> None:
    sh("nvidia-smi; nproc; free -g | head -2; df -h /tmp | tail -1")
    sh(
        f"git clone -q https://codeberg.org/Satyanshgaur/vaad {SRC} && git -C {SRC} checkout -q {JOB['commit']}"
    )
    sh(
        f"cd {SRC} && pip install -q -e . httpx pyyaml jsonschema huggingface_hub indic-transliteration"
    )
    sh(
        f"git clone -q https://github.com/ggml-org/llama.cpp {LLAMA} && git -C {LLAMA} checkout -q {JOB.get('llama_cpp', 'df9beac')}"
    )
    arch = (
        subprocess.run(
            "nvidia-smi --query-gpu=compute_cap --format=csv,noheader | head -1",
            shell=True,
            capture_output=True,
            text=True,
        )
        .stdout.strip()
        .replace(".", "")
    )
    sh(
        f"cd {LLAMA} && cmake -B build -DGGML_CUDA=ON -DCMAKE_CUDA_ARCHITECTURES={arch or '75'} "
        f"-DLLAMA_CURL=OFF -DCUDA_cuda_driver_LIBRARY=/usr/local/nvidia/lib64/libcuda.so -DCMAKE_BUILD_TYPE=Release > /tmp/cmake.log && "
        f"cmake --build build --target llama-server -j$(nproc) 2>&1 | tail -2"
    )


def fetch(key: str) -> Path:
    from huggingface_hub import hf_hub_download

    name, repo, filename, _, want = MODEL_SPECS[key]
    for attempt in range(6):  # the CDN returns transient 500s
        try:
            path = Path(hf_hub_download(repo, filename, local_dir=MODELS / name))
            break
        except Exception as error:
            print(f"download failed ({attempt + 1}/6): {str(error)[:120]}", flush=True)
            time.sleep(15 * (attempt + 1))
    else:
        raise RuntimeError(f"could not download {repo}/{filename}")
    got = sha256(path)
    print(f"{name}: sha256 {'MATCH' if got == want else 'DIFFERS'} {got}", flush=True)
    (OUT / "model-hashes.txt").open("a").write(
        f"{name} {got} {'match' if got == want else 'differs'}\n"
    )
    return path


def run_arm(key: str, arm: str, phase: dict) -> None:
    name, _, _, flags, _ = MODEL_SPECS[key]
    out = OUT / f"{phase['prefix']}-{name}-{arm}"
    if (out / "summary.json").exists():
        return
    out.mkdir(parents=True, exist_ok=True)
    config = WORK / f"{arm}.yaml"
    config.write_text(
        "gateway_enabled: true\n"
        f"small: {{url: 'http://127.0.0.1:8080', model: {name}}}\n"
        "grammar: {enabled: false, retry: true}\n"
        f"canon: {{mode: '{arm}', ref_date: '{JOB['ref_date']}'}}\n"
        f"trace_path: {out}/gateway-trace.jsonl\n"
    )
    gateway = subprocess.Popen(
        ["vaad", "serve", "--config", str(config), "--port", "8100"],
        stdout=open(WORK / "vaad.log", "a"),
        stderr=subprocess.STDOUT,
    )
    try:
        wait_http("http://127.0.0.1:8100/healthz", 90)
        cmd = [
            sys.executable,
            "-m",
            "harness.run",
            "--tasks",
            phase["tasks"],
            "--base-url",
            "http://127.0.0.1:8100",
            "--model",
            name,
            "--quant",
            "Q4_K_M",
            *flags,
            "--gateway",
            f"canon-{arm}",
            "--source",
            *phase["sources"],
            "--out",
            str(out),
            "--resume",
        ]
        if phase.get("limit"):
            cmd += ["--limit", str(phase["limit"])]
        for attempt in range(5):
            if subprocess.run(cmd, cwd=SRC).returncode == 0:
                break
            print(f"harness failed (attempt {attempt + 1}); retrying", flush=True)
            time.sleep(10)
        else:
            raise RuntimeError(f"harness failed 5 times: {out.name}")
    finally:
        gateway.terminate()
        gateway.wait()


def main() -> None:
    os.environ["HF_HUB_DISABLE_XET"] = "1"  # plain HTTP download; the Xet path failed with 500s
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "job.json").write_text(json.dumps(JOB, indent=2))
    setup()
    server = LLAMA / "build" / "bin" / "llama-server"
    for key in JOB["models"]:
        model = fetch(key)
        llama = subprocess.Popen(
            [str(server), "-m", str(model), "--jinja", "-ngl", "99", "-c", "8192",
             "--cache-ram", "2048", "--host", "127.0.0.1", "--port", "8080", "--no-webui"],
            stdout=(WORK / f"llama-{key}.log").open("w"), stderr=subprocess.STDOUT)  # fmt: skip
        try:
            wait_http("http://127.0.0.1:8080/health", 600)
            for phase in JOB["phases"]:
                if key not in phase.get("models", JOB["models"]):
                    continue
                for arm in phase["arms"]:
                    run_arm(key, arm, phase)
                    print(
                        f"done {phase['prefix']} {key} {arm} {time.strftime('%H:%M:%S')}",
                        flush=True,
                    )
        finally:
            llama.terminate()
            llama.wait()
        shutil.rmtree(MODELS / MODEL_SPECS[key][0], ignore_errors=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
