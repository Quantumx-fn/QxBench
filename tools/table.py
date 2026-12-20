#!/usr/bin/env python3
"""Print benchmark results as a Markdown table."""

import json
import pathlib

from validate import problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def main():
    records = []

    for path in sorted(RESULTS.glob("*.json")):
        if path.name == "schema.json":
            continue

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as e:
            print(f"Warning: {path.name}: {e}")
            continue

        items = data if isinstance(data, list) else [data]

        for i, record in enumerate(items):
            errors = problems(record)

            if errors:
                for error in errors:
                    print(f"Warning: {path.name} record {i}: {error}")
                continue

            records.append(record)

    records.sort(
        key=lambda r: (
            r["algorithm"],
            r["target"],
            r["case"],
            r.get("build", ""),
        )
    )

    print("| Algorithm | Target | Case | Build | Stack (bytes) | Cycles | Clock (Hz) | Implementation | Commit |")
    print("|---|---|---|---|---:|---:|---:|---|---|")

    for r in records:
        impl = r["implementation"]
        cycles = r["cycles"]
        clock = r.get("clock_hz")

        print(
            f"| {r['algorithm']} "
            f"| {r['target']} "
            f"| {r['case']} "
            f"| {r.get('build', '')} "
            f"| {r['stack_bytes']} "
            f"| {'' if cycles is None else cycles} "
            f"| {'' if clock is None else clock} "
            f"| [{impl['source']}]({impl['source']}) "
            f"| `{impl['revision']}` |"
        )


if __name__ == "__main__":
    main()
