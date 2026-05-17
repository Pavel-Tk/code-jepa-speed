from __future__ import annotations

import argparse
import difflib
import json
import os
import sys
from pathlib import Path
from typing import Any


DEFAULT_PROJECT_ROOT = Path(r"C:\Software_projects\Sundai\May17")


def _project_root(value: str | None) -> Path:
    if value:
        root = Path(value).expanduser().resolve()
    elif os.environ.get("CODE_JEPA_ROOT"):
        root = Path(os.environ["CODE_JEPA_ROOT"]).expanduser().resolve()
    else:
        root = DEFAULT_PROJECT_ROOT
    required = [root / "src" / "app.py", root / "src" / "optimizer.py", root / "models" / "jepa.pt"]
    missing = [str(path) for path in required if not path.exists()]
    if missing:
        raise SystemExit(
            "Code-JEPA project root is invalid or not built. Missing: "
            + ", ".join(missing)
            + ". Pass --project-root or set CODE_JEPA_ROOT."
        )
    return root


def _bootstrap(root: Path) -> None:
    os.chdir(root)
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)


def _read_source(args: argparse.Namespace) -> str:
    if args.source_file:
        return Path(args.source_file).read_text(encoding="utf-8")
    if args.source is not None:
        return args.source
    if args.stdin:
        return sys.stdin.read()
    raise SystemExit("Provide --source-file, --source, or --stdin.")


def _clean_prediction(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "predicted_ms": float(result["predicted_ms"]),
        "predicted_log_ms": float(result["predicted_log_ms"]),
        "band_ms": [float(v) for v in result.get("band_ms", [])],
        "umap_xy": [float(v) for v in result["umap_xy"]],
        "neighbors": [
            {
                "id": str(item["id"]),
                "category": str(item["category"]),
                "median_ms": float(item["median_ms"]),
            }
            for item in result.get("neighbors", [])
        ],
    }


def _diff(original: str, optimized: str) -> str:
    return "\n".join(
        difflib.unified_diff(
            original.strip().splitlines(),
            optimized.strip().splitlines(),
            fromfile="original",
            tofile="optimized",
            lineterm="",
        )
    )


def _print_json(payload: dict[str, Any]) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _predict(args: argparse.Namespace) -> dict[str, Any]:
    root = _project_root(args.project_root)
    _bootstrap(root)
    from src.app import predict

    source = _read_source(args)
    result = _clean_prediction(predict(source))
    return {"mode": "predict", "project_root": str(root), "prediction": result}


def _optimize(args: argparse.Namespace) -> dict[str, Any]:
    root = _project_root(args.project_root)
    _bootstrap(root)
    from src.optimizer import DEFAULT_CANONICAL_INPUT, optimize

    source = _read_source(args)
    canonical_input = args.canonical_input or DEFAULT_CANONICAL_INPUT
    results = optimize(
        source,
        canonical_input=canonical_input,
        rounds=args.rounds,
        beam_width=args.beam_width,
    )
    best = results[0]
    return {
        "mode": "optimize",
        "project_root": str(root),
        "canonical_input": canonical_input,
        "best": {
            "speedup_factor": float(best["speedup_factor"]),
            "baseline_ms": float(best["baseline_ms"]),
            "actual_ms": float(best["actual_ms"]),
            "predicted_ms": float(best["predicted_ms"]),
            "rule_chain": [str(rule) for rule in best["rule_chain"]],
            "source": str(best["source"]),
            "diff": _diff(source, str(best["source"])),
            "search_trail_len": len(best.get("search_trail_xy", [])),
        },
        "candidate_count": len(results),
    }


def _print_human(payload: dict[str, Any]) -> None:
    if payload["mode"] == "predict":
        pred = payload["prediction"]
        print(f"Predicted runtime: {pred['predicted_ms']:.2f} ms")
        if pred["band_ms"]:
            lo, hi = pred["band_ms"]
            print(f"Band: {lo:.2f} to {hi:.2f} ms")
        print(f"UMAP: {pred['umap_xy']}")
        print("Nearest neighbors:")
        for item in pred["neighbors"]:
            print(f"- {item['id']} {item['category']} {item['median_ms']:.2f} ms")
        return

    best = payload["best"]
    print(f"Speedup: {best['speedup_factor']:.2f}x")
    print(f"Actual: {best['baseline_ms']:.2f} ms -> {best['actual_ms']:.2f} ms")
    print(f"Predicted winner: {best['predicted_ms']:.2f} ms")
    rules = " -> ".join(best["rule_chain"]) if best["rule_chain"] else "no rewrite"
    print(f"Rules: {rules}")
    print("\nOptimized source:\n")
    print(best["source"])
    if best["diff"]:
        print("\nDiff:\n")
        print(best["diff"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Predict or optimize Python runtime with local Code-JEPA.")
    parser.add_argument("--project-root", help="Path to the Code-JEPA project root.")
    parser.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")

    source_group = argparse.ArgumentParser(add_help=False)
    source_group.add_argument("--project-root", help="Path to the Code-JEPA project root.")
    source_group.add_argument("--json", action="store_true", help="Emit machine-readable JSON.")
    source = source_group.add_mutually_exclusive_group()
    source.add_argument("--source-file", help="Path to a Python file containing def f(x).")
    source.add_argument("--source", help="Inline Python source containing def f(x).")
    source.add_argument("--stdin", action="store_true", help="Read Python source from stdin.")

    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("predict", parents=[source_group], help="Predict runtime.")

    opt = sub.add_parser("optimize", parents=[source_group], help="Find a faster variant.")
    opt.add_argument("--canonical-input", default=None, help="Python expression used as x for actual timing.")
    opt.add_argument("--rounds", type=int, default=4)
    opt.add_argument("--beam-width", type=int, default=8)

    args = parser.parse_args()
    payload = _predict(args) if args.command == "predict" else _optimize(args)
    if args.json:
        _print_json(payload)
    else:
        _print_human(payload)


if __name__ == "__main__":
    main()
