---
name: code-jepa-speed
description: Predict and optimize Python function runtime with the local Code-JEPA project. Use when Claude needs to estimate the speed of a Python code snippet, predict runtime, optimize code for speed, find faster variants, run JEPA-guided optimization, or improve inefficient Python code using the trained Code-JEPA models.
allowed-tools:
  - Bash
  - Read
  - Write
---

# Code-JEPA Speed

Use the bundled CLI wrapper to call the local Code-JEPA runtime predictor and latent-guided optimizer.

The target code must define a Python function named `f` with exactly one required positional argument:

```python
def f(x):
    ...
```

## Commands

Run from any directory. The wrapper defaults to the local project at `C:\Software_projects\Sundai\May17`. Override with `--project-root` or `CODE_JEPA_ROOT` if needed.

### Predict speed

Use this when the user asks how fast a snippet is expected to run.

```bash
python "$HOME/.claude/skills/code-jepa-speed/scripts/code_jepa_speed.py" predict --source-file snippet.py --json
```

Report:
- `predicted_ms`
- `band_ms` if present
- `umap_xy`
- nearest neighbors and their measured runtimes

### Optimize speed

Use this when the user asks to optimize, speed up, improve performance, or find a faster variant.

```bash
python "$HOME/.claude/skills/code-jepa-speed/scripts/code_jepa_speed.py" optimize --source-file snippet.py --canonical-input "list(range(2000)) * 2" --json
```

The canonical input is the value passed as `x` during actual timing and equivalence checks. Pick a representative workload if the user does not provide one.

Report:
- speedup factor
- baseline actual ms
- optimized actual ms
- predicted ms for the winner
- applied rule chain
- optimized source
- unified diff

## Input Handling

Prefer writing the snippet to a temporary `.py` file and passing `--source-file`. For short snippets, `--source` is acceptable. For pasted code, stdin is also supported:

```bash
python "$HOME/.claude/skills/code-jepa-speed/scripts/code_jepa_speed.py" predict --stdin --json < snippet.py
```

## Supported Optimizations

The optimizer searches AST rewrites already implemented by the Code-JEPA project:

- list membership to set-backed membership
- recursive function memoization with `functools.cache`
- append loop to list comprehension
- handwritten sort to `sorted(x)`
- boolean found-flag loop to early return
- manual dictionary counting to `collections.Counter`

If no speedup is found, say that no supported rewrite matched the snippet or that the measured candidate did not preserve output for the canonical input.

## Constraints

- Do not claim general algorithm discovery. This is JEPA-guided search over known mutation rules.
- Actual speedups are measured only for final candidates on the canonical input.
- `ast.unparse()` may reformat code and strip comments.
- If the model files are missing, report that Code-JEPA has not been built or trained in the configured project root.
