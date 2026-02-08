# HandWaveControl — Clean Project Snapshot

This `project_clean` folder contains cleaned non-code artifacts and a minimal guide.

## Structure
- `docs/` — diagnostic reports, patch files, logs, summaries
- `archive/` — archived large binaries / old virtualenvs / heavy files
- `extras/` — screenshots and exported images
- `datasets/` — copies of datasets (read-only snapshot)
- `clean_src/` — (left empty) copy your cleaned source code here if you want

## Quick start (development)
1. Create a virtualenv (recommended): `python -m venv .venv`
2. Activate the env and install requirements: `pip install -r requirements.txt`
3. Train model: `python run_training.py` (or use existing models in `models/`)
4. Run the app: `python -u main.py`

## Notes
- This snapshot does not delete files. Everything moved from repo root is preserved under `project_clean/`.
- Review contents before committing.
