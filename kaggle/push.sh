#!/usr/bin/env bash
# Embed job.json into run.py and push it as the Kaggle kernel (private, GPU, internet on).
set -euo pipefail
cd "$(dirname "$0")"
rm -rf build && mkdir build
python3 - <<'PY'
import json, pathlib
job = json.dumps(json.loads(pathlib.Path("job.json").read_text()))
src = pathlib.Path("run.py").read_text().replace("__JOB__", job)
pathlib.Path("build/run.py").write_text(src)
PY
cp kernel-metadata.json build/
kaggle kernels push -p build
