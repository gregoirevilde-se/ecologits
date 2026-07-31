"""
Update TTFT values in ecologits/data/models.json.

Two modes
---------
1. --csv PATH  : read benchmark data exported from https://artificialanalysis.ai/models#latency
                 Expected CSV columns: model, provider, ttft  (TTFT in seconds)
                 Unrecognised column names are normalised automatically.
2. --derive-only : skip the CSV fetch; only derive TTFT for models that have no value yet,
                   using a linear regression fit over the existing (active_params, gpu_count) → ttft
                   pairs already present in models.json.

Both modes add a `ttft_source` field to every updated deployment entry:
  - "benchmark" : value came from the CSV / benchmark data
  - "derived"   : value was inferred from the regression fallback

Usage
-----
  # Update from a CSV exported from artificialanalysis.ai, then derive missing ones:
  python scripts/update_ttft.py --csv ~/Downloads/artificialanalysis_latency.csv

  # Only fill in missing TTFT via regression (no external data):
  python scripts/update_ttft.py --derive-only

CSV format expected from artificialanalysis.ai
-----------------------------------------------
The page lets you copy/download a table.  Save as CSV with at minimum:
  model, provider, ttft   (TTFT column header may include units, e.g. "TTFT (s)")

Aliases accepted for column names (case-insensitive, spaces/underscores ignored):
  - model     : model, model_name, name
  - provider  : provider
  - ttft      : ttft, time_to_first_token, ttft_s, ttft_seconds, median_ttft
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path
from typing import Optional

import numpy as np

MODELS_JSON = Path(__file__).parent.parent / "ecologits" / "data" / "models.json"
GPU_MEMORY_GB = 80.0
BITS = 16


# ---------------------------------------------------------------------------
# Architecture helpers
# ---------------------------------------------------------------------------

def _scalar_or_mid(v: object) -> Optional[float]:
    """Return the scalar value or midpoint of a min/max dict."""
    if v is None:
        return None
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, dict):
        if "active" in v:
            active = v["active"]
            return _scalar_or_mid(active)
        if "total" in v and "active" not in v:
            return _scalar_or_mid(v["total"])
        if "min" in v and "max" in v:
            return (float(v["min"]) + float(v["max"])) / 2
    return None


def get_active_params(arch: dict) -> Optional[float]:
    """Return active parameter count (in billions) for regression input."""
    p = arch.get("active_parameters") or arch.get("parameters")
    if isinstance(p, dict):
        active = p.get("active")
        if active is not None:
            return _scalar_or_mid(active)
        return _scalar_or_mid(p.get("total"))
    return _scalar_or_mid(p)


def gpu_required(active_params: float) -> int:
    """Round-up in base-2 number of A100-80GB GPUs needed."""
    mem = 1.2 * active_params * BITS / 8
    n = math.ceil(mem / GPU_MEMORY_GB)
    return 2 ** math.ceil(math.log2(max(n, 1)))


# ---------------------------------------------------------------------------
# CSV normalisation
# ---------------------------------------------------------------------------

_COL_ALIASES: dict[str, list[str]] = {
    "model": ["model", "model_name", "name"],
    "provider": ["provider"],
    "ttft": ["ttft", "time_to_first_token", "ttft_s", "ttft_seconds", "median_ttft"],
}


def _norm(s: str) -> str:
    return re.sub(r"[\s_()\[\]]+", "", s).lower()


def _resolve_columns(header: list[str]) -> dict[str, str]:
    """Map canonical name → actual CSV column name."""
    norm_map = {_norm(h): h for h in header}
    resolved: dict[str, str] = {}
    for canonical, aliases in _COL_ALIASES.items():
        for alias in aliases:
            key = _norm(alias)
            if key in norm_map:
                resolved[canonical] = norm_map[key]
                break
    return resolved


def load_csv(path: Path) -> list[dict]:
    """Load CSV benchmark data, returning list of {model, provider, ttft} dicts."""
    import csv

    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        header = reader.fieldnames or []
        col_map = _resolve_columns(list(header))

        missing = [c for c in ("model", "ttft") if c not in col_map]
        if missing:
            sys.exit(
                f"CSV is missing required columns: {missing}\n"
                f"  Found columns: {header}\n"
                f"  Expected column names (any alias): {_COL_ALIASES}"
            )

        rows = []
        for row in reader:
            model = row[col_map["model"]].strip()
            provider = row[col_map["provider"]].strip().lower() if "provider" in col_map else ""
            try:
                ttft = float(row[col_map["ttft"]])
            except (ValueError, TypeError):
                continue
            if model and ttft > 0:
                rows.append({"model": model, "provider": provider, "ttft": ttft})
    return rows


# ---------------------------------------------------------------------------
# Matching
# ---------------------------------------------------------------------------

def _norm_name(s: str) -> str:
    return re.sub(r"[-_/.: ]+", "", s).lower()


def match_benchmark(
    benchmark_rows: list[dict],
    models: list[dict],
) -> dict[tuple[str, str], float]:
    """
    Return dict mapping (provider, name) → benchmark_ttft.

    Matching strategy (tried in order):
    1. Exact (provider + model name after normalisation)
    2. Model name only (normalised), when a single models.json entry matches
    """
    bench_exact: dict[tuple[str, str], float] = {}
    bench_by_name: dict[str, list[float]] = {}
    for row in benchmark_rows:
        key = (_norm_name(row["provider"]), _norm_name(row["model"]))
        bench_exact[key] = row["ttft"]
        bench_by_name.setdefault(_norm_name(row["model"]), []).append(row["ttft"])

    result: dict[tuple[str, str], float] = {}
    for m in models:
        prov = m.get("provider", "")
        name = m.get("name", "")
        key_exact = (_norm_name(prov), _norm_name(name))
        if key_exact in bench_exact:
            result[(prov, name)] = bench_exact[key_exact]
            continue
        name_key = _norm_name(name)
        if name_key in bench_by_name:
            vals = bench_by_name[name_key]
            if len(vals) == 1:
                result[(prov, name)] = vals[0]
    return result


# ---------------------------------------------------------------------------
# Regression fallback
# ---------------------------------------------------------------------------

def fit_ttft_model(models: list[dict]) -> tuple[np.ndarray, int]:
    """
    Fit OLS: ttft ~ active_params + gpu_count + intercept
    over all models that already have a benchmark TTFT value.

    Returns (coefs, n_training_samples).
    """
    rows = []
    for m in models:
        dep = m.get("deployment") or {}
        ttft = dep.get("ttft")
        if not ttft or dep.get("ttft_source") == "derived":
            continue
        params = get_active_params(m.get("architecture", {}))
        if params is None:
            continue
        rows.append((params, gpu_required(params), float(ttft)))

    if len(rows) < 3:
        sys.exit("Not enough models with known TTFT to fit the regression model.")

    params_arr = np.array([r[0] for r in rows])
    gpu_arr = np.array([r[1] for r in rows])
    ttft_arr = np.array([r[2] for r in rows])
    X = np.column_stack([params_arr, gpu_arr, np.ones(len(rows))])
    coefs, *_ = np.linalg.lstsq(X, ttft_arr, rcond=None)
    return coefs, len(rows)


def derive_ttft(arch: dict, coefs: np.ndarray) -> Optional[float]:
    """Apply regression coefficients to predict TTFT for a model."""
    params = get_active_params(arch)
    if params is None:
        return None
    gpu = gpu_required(params)
    pred = float(coefs[0] * params + coefs[1] * gpu + coefs[2])
    return round(max(pred, 0.05), 3)


# ---------------------------------------------------------------------------
# Main update logic
# ---------------------------------------------------------------------------

def update_models_json(
    benchmark_map: dict[tuple[str, str], float],
    derive_missing: bool = True,
) -> None:
    with open(MODELS_JSON) as fh:
        data = json.load(fh)

    models = data["models"]

    # Apply benchmark values first
    benchmark_count = 0
    for m in models:
        key = (m.get("provider", ""), m.get("name", ""))
        if key in benchmark_map:
            dep = m.get("deployment") or {}
            dep["ttft"] = round(benchmark_map[key], 3)
            dep["ttft_source"] = "benchmark"
            m["deployment"] = dep
            benchmark_count += 1

    # Derive missing values via regression
    derived_count = 0
    if derive_missing:
        coefs, n_train = fit_ttft_model(models)
        alpha, beta, intercept = coefs
        print(
            f"  Regression fit (n={n_train}): "
            f"ttft = {alpha:.6f}×params + {beta:.6f}×gpu + {intercept:.6f}"
        )

        for m in models:
            dep = m.get("deployment") or {}
            if dep.get("ttft") is not None:
                continue
            arch = m.get("architecture", {})
            pred = derive_ttft(arch, coefs)
            if pred is None:
                continue
            dep["ttft"] = pred
            dep["ttft_source"] = "derived"
            m["deployment"] = dep
            derived_count += 1

    with open(MODELS_JSON, "w") as fh:
        json.dump(data, fh, indent=2)
        fh.write("\n")

    print(
        f"  Updated {benchmark_count} models from benchmark data, "
        f"{derived_count} models via regression derivation."
    )
    print(f"  Wrote: {MODELS_JSON}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--csv",
        metavar="PATH",
        type=Path,
        help="CSV file exported from https://artificialanalysis.ai/models#latency",
    )
    group.add_argument(
        "--derive-only",
        action="store_true",
        help="Skip CSV; only fill missing TTFT via regression fallback.",
    )
    parser.add_argument(
        "--no-derive",
        action="store_true",
        help="When --csv is provided, do not apply regression fallback for unmatched models.",
    )
    args = parser.parse_args()

    if args.derive_only:
        print("Mode: derive-only (regression fallback for models with no TTFT)")
        update_models_json(benchmark_map={}, derive_missing=True)
    else:
        csv_path: Path = args.csv
        if not csv_path.exists():
            sys.exit(f"File not found: {csv_path}")
        print(f"Loading benchmark data from: {csv_path}")
        with open(MODELS_JSON) as fh:
            models = json.load(fh)["models"]
        benchmark_rows = load_csv(csv_path)
        print(f"  Read {len(benchmark_rows)} benchmark rows.")
        benchmark_map = match_benchmark(benchmark_rows, models)
        print(f"  Matched {len(benchmark_map)} models.")
        update_models_json(benchmark_map=benchmark_map, derive_missing=not args.no_derive)


if __name__ == "__main__":
    main()
