#!/usr/bin/env python3
"""Print benchmark results as a Markdown table."""

import json
import pathlib
import sys
from urllib.parse import quote, urlsplit

from validate import problems

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"


def clean(value):
    """Keep values safe inside Markdown table cells."""
    return str(value).replace("|", r"\|").replace("\r", " ").replace("\n", " ").strip()


def source_link(source):
    """Link only HTTPS sources."""
    try:
        parsed = urlsplit(source)
    except ValueError:
        return clean(source)

    if parsed.scheme != "https" or not parsed.netloc:
        return clean(source)

    label = parsed.path.strip("/")
    if label.endswith(".git"):
        label = label[:-4]
    label = clean(label or parsed.netloc)

    url = quote(source, safe=":/?#[]@!$&'*+,;=%")
    return f"[{label}]({url})"


def main():
    records = []

    for path in sorted(RESULTS.glob("*.json")):
        if path.name == "schema.json":
            continue

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError, RecursionError) as e:
            print(f"Warning: {path.name}: {e}", file=sys.stderr)
            continue

        items = data if isinstance(data, list) else [data]

        for i, record in enumerate(items):
            errors = problems(record)

            if errors:
                for error in errors:
                    print(
                        f"Warning: {path.name} record {i}: {error}",
                        file=sys.stderr,
                    )
                continue

            records.append(record)

    records.sort(
        key=lambda r: (
            r["algorithm"],
            r.get("parameters", ""),
            r["target"],
            r["case"],
            r.get("build", ""),
        )
    )

    print("| Algorithm | Parameters | Target | Case | Build | Stack (bytes) | Cycles | Clock (Hz) | Implementation | Commit |")
    print("|---|---|---|---|---|---:|---:|---:|---|---|")

    for r in records:
        impl = r["implementation"]
        cycles = r["cycles"]
        clock = r.get("clock_hz")
        revision = str(impl["revision"]).replace("`", "")

        print(
            f"| {clean(r['algorithm'])} "
            f"| {clean(r.get('parameters', ''))} "
            f"| {clean(r['target'])} "
            f"| {clean(r['case'])} "
            f"| {clean(r.get('build', ''))} "
            f"| {clean(r['stack_bytes'])} "
            f"| {'' if cycles is None else clean(cycles)} "
            f"| {'' if clock is None else clean(clock)} "
            f"| {source_link(impl['source'])} "
            f"| `{clean(revision)}` |"
        )


if __name__ == "__main__":
    main()
