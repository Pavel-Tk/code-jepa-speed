# Code-JEPA Speed

Claude/Codex skill wrapper for predicting and optimizing Python function runtime with a local Code-JEPA project.

This skill calls a trained Code-JEPA runtime predictor and a JEPA-guided optimizer from a local project root. It expects snippets to define a Python function named `f` with exactly one required positional argument:

```python
def f(x):
    ...
```

## Contents

- `SKILL.md` - Skill instructions for using the wrapper from Claude/Codex.
- `scripts/code_jepa_speed.py` - CLI wrapper for prediction and optimization.

## Requirements

- Python 3.10+
- A built Code-JEPA project containing:
  - `src/app.py`
  - `src/optimizer.py`
  - `models/jepa.pt`

By default, the wrapper looks for the Code-JEPA project at:

```text
C:\Software_projects\Sundai\May17
```

You can override that path with `--project-root` or the `CODE_JEPA_ROOT` environment variable.

## Predict Runtime

```bash
python scripts/code_jepa_speed.py predict --source-file snippet.py --json
```

The JSON output includes:

- `predicted_ms`
- `predicted_log_ms`
- `band_ms`
- `umap_xy`
- nearest neighbors and measured runtimes

## Optimize Runtime

```bash
python scripts/code_jepa_speed.py optimize --source-file snippet.py --canonical-input "list(range(2000)) * 2" --json
```

The canonical input is the value passed as `x` during timing and equivalence checks.

The output includes:

- speedup factor
- baseline runtime
- optimized runtime
- predicted runtime for the winning candidate
- applied rule chain
- optimized source
- unified diff

## Supported Rewrite Families

The optimizer searches over known rewrite rules from the local Code-JEPA project, including:

- list membership to set-backed membership
- recursive memoization with `functools.cache`
- append loops to list comprehensions
- handwritten sort to `sorted(x)`
- found-flag loops to early returns
- manual dictionary counting to `collections.Counter`

## Notes

This wrapper does not claim general algorithm discovery. It runs JEPA-guided search over optimization rules already implemented by the local Code-JEPA project, and final candidate speedups are measured against the supplied canonical input.
