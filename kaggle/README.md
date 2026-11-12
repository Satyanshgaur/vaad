# Kaggle runner

Runs harness arms on a Kaggle GPU when the local one is busy. `job.json` says what to run; `run.py` builds
llama.cpp (the commit pinned in harness/models.yaml), downloads the GGUFs, checks their SHA-256 against the
local hashes, and runs each arm through the gateway exactly as scripts/run_*.sh do.

    kaggle/push.sh                                  # embeds job.json and starts the job
    kaggle kernels status satyanshgaur1/vaad-eval
    kaggle kernels output satyanshgaur1/vaad-eval -p ../kaggle-out

Compare arms only within one job: the GPU differs from the local RTX 3050, so absolute numbers can shift.
Results are copied into `harness/reports/` with the job's prefix and reported with that caveat.
