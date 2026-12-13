# Notes for Claude

## harness2/

Harness² research framework (Python 3.12, uv). Set up the core package with:

```bash
cd harness2
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e '.[render]'
harness2-demo --output runs/demo --k 2   # no credentials needed
```

Tests: `uv pip install pytest && python -m pytest -q` (70 passed in a past session).

Benchmark setup (`harness2-setup lab|jb|wb`) downloads several GB into `harness2/dependencies/`,
which is gitignored: never commit it, `.venv/`, `runs/` or `.env`.

Known issues from a past cloud session (LAB setup):
- The OpenCode dependency install needs host `pkg.pr.new` (added to the Default environment's allowed hosts).
- The GitHub API tarball for `anomalyco/ghostty-web#20bd361` was blocked (403). Workaround used: clone that repo
  over git, `git archive --prefix=anomalyco-ghostty-web-20bd361/ 20bd3613f59dfc0f088a9aec498db2fa1a08b768 | gzip -n`
  (matches the lockfile's sha512), serve it at `repos/anomalyco/ghostty-web/tarball/20bd361` with a local
  `python3 -m http.server`, and run setup with `GITHUB_API_URL=http://127.0.0.1:<port>`.
- Model runs need `.env` (copy `.env.example`): `GOOGLE_CLOUD_PROJECT`, `HARNESS2_SOLVER_MODEL`,
  `HARNESS2_JUDGE_MODEL`, plus Google Cloud credentials. None were configured yet.

## i-have-adhd/

A Claude Code plugin (MIT, by Ayoub Ghriss; upstream github.com/ayghri/i-have-adhd) that shapes replies for an
ADHD reader. Install and usage are in `i-have-adhd/README.md` and `i-have-adhd/INSTALL.md`. Its `.github/`
folder is inert here (only the repository root's `.github/` runs).
