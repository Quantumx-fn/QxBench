#!/usr/bin/env python3
"""
passbudget: how much of a ground station pass do signatures cost?

A satellite in low Earth orbit is in view of a ground station for a few
minutes at a time, and the uplink is slow. Every command or update the
satellite accepts must carry a signature, and post quantum signatures are
much larger than the elliptic curve ones flying today. This simulator shows
what that does to a pass, for each scheme.

    python3 sim/passbudget.py
    python3 sim/passbudget.py --bps 9600 --pass-minutes 8 --commands 40
    python3 sim/passbudget.py --results results/my-board.json --clock-mhz 100

Sizes come from the standards (FIPS 204, FIPS 205, RFC 8554, RFC 8391,
FIPS 186). Verification time is only shown when you give measured cycles,
from a QxBench results file or --cycles; this tool never guesses it.
Python 3.8 or later, standard library only.
"""

import argparse
import json
import sys

# name: (signature bytes, public key bytes, note)
SCHEMES = {
    "Ed25519": (64, 32, "classical, broken by a large quantum computer"),
    "ECDSA-P384": (96, 97, "classical, broken by a large quantum computer"),
    "ML-DSA-44": (2420, 1312, "FIPS 204, lattice"),
    "ML-DSA-65": (3309, 1952, "FIPS 204, lattice"),
    "ML-DSA-87": (4627, 2592, "FIPS 204, lattice"),
    "SLH-DSA-SHA2-128s": (7856, 32, "FIPS 205, stateless hash based"),
    "SLH-DSA-SHA2-256s": (29792, 64, "FIPS 205, stateless hash based"),
    "LMS": (1452, 56, "RFC 8554, SHA-256, H10, W8; stateful"),
    "HSS": (2964, 56, "RFC 8554, two LMS levels H10 W8; stateful"),
    "XMSS": (2500, 68, "RFC 8391, SHA2_10_256; stateful"),
}


def seconds(nbytes, bps, efficiency):
    """Time to send nbytes over a link of bps bits per second, of which only
    `efficiency` is payload after framing, coding and retransmission."""
    return nbytes * 8 / (bps * efficiency)


def load_cycles(path):
    """Median cycles per algorithm for the verify case of a results file."""
    with open(path, encoding="utf-8") as f:
        records = json.load(f)
    if isinstance(records, dict):
        records = [records]
    found = {}
    for r in records:
        if r.get("case") == "verify" and r.get("cycles") is not None:
            found.setdefault(r["algorithm"], []).append(r["cycles"])
    return {a: sorted(v)[len(v) // 2] for a, v in found.items()}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1], formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--bps", type=float, action="append", help="uplink rate in bits per second; repeat to compare (default 1200, 9600 and 64000)")
    ap.add_argument("--efficiency", type=float, default=0.8, help="share of the link left for payload after framing and coding (default 0.8)")
    ap.add_argument("--pass-minutes", type=float, default=8.0, help="usable minutes of one pass (default 8)")
    ap.add_argument("--commands", type=int, default=20, help="separately signed commands sent in one pass (default 20)")
    ap.add_argument(
        "--manifest",
        action="store_true",
        help="compare per-command signatures with one signed manifest",
    )
    ap.add_argument("--results", help="a QxBench results file with measured verify cycles")
    ap.add_argument("--cycles", action="append", default=[], metavar="ALG=N", help="measured verify cycles for one algorithm, for example ML-DSA-65=1500000")
    ap.add_argument("--clock-mhz", type=float, help="core clock the cycles were measured at")
    a = ap.parse_args(argv)

    rates = a.bps or [1200.0, 9600.0, 64000.0]
    if not 0 < a.efficiency <= 1:
        ap.error("--efficiency must be above 0 and at most 1")

    cycles = load_cycles(a.results) if a.results else {}
    for item in a.cycles:
        name, _, n = item.partition("=")
        if name not in SCHEMES or not n.isdigit():
            ap.error(f"--cycles wants ALG=N with ALG one of {', '.join(SCHEMES)}")
        cycles[name] = int(n)
    if cycles and not a.clock_mhz:
        ap.error("give --clock-mhz with measured cycles")
    pass_s = a.pass_minutes * 60
    if not a.manifest:
        print(f"A pass of {a.pass_minutes:g} minutes, {a.commands} signed commands, {a.efficiency:.0%} of the link left for payload.")
        print("Each cell is the share of the pass spent sending signatures alone.\n")

        head = f"{'scheme':<19}{'signature':>10}{'key':>7}" + "".join(f"{f'{r:g} bps':>12}" for r in rates)
        if cycles:
            head += f"{'verify':>14}"
        print(head)
        print("-" * len(head))
        for name, (sig, pk, _) in SCHEMES.items():
            row = f"{name:<19}{sig:>10,}{pk:>7,}"
            for r in rates:
                share = seconds(sig * a.commands, r, a.efficiency) / pass_s
                row += f"{share:>12.1%}" if share < 10 else f"{'> 1000%':>12}"
            if cycles:
                c = cycles.get(name)
                row += f"{c / (a.clock_mhz * 1000):>12.2f}ms" if c else f"{'not measured':>14}"
            print(row)

        print("\nWhat to notice")
        print("* Above 100% the signatures alone do not fit in the pass at that rate.")
        print("* One signature over a manifest of hashes, instead of one per command, divides the cost by the number of commands.")
        print("* Stateful schemes (LMS, HSS, XMSS) are small, but the signer must never reuse a one time key.")
        print("* The public key is usually stored on board once, so its size costs memory, not link time.")
        if not cycles:
            print("* Add measured cycles (--results or --cycles with --clock-mhz) to see verification time.")
    else:
        print(f"A pass of {a.pass_minutes:g} minutes, {a.commands} signed commands, {a.efficiency:.0%} of the link left for payload.")
        print("Comparison: one signature per command vs one signed manifest.\n")

        head = f"{'scheme':<19}{'signature':>10}"
        for r in rates:
            head += f"{f'{r:g} per-cmd':>15}{f'{r:g} manifest':>15}"
        if cycles:
            head += f"{'verify':>14}"
        print(head)
        print("-" * len(head))

        for name, (sig, pk, _) in SCHEMES.items():
            row = f"{name:<19}{sig:>10,}"
            per_command_bytes = sig * a.commands
            manifest_bytes = sig + (32 * a.commands)

            for r in rates:
                per_share = seconds(per_command_bytes, r, a.efficiency) / pass_s
                manifest_share = seconds(manifest_bytes, r, a.efficiency) / pass_s

                per_text = f"{per_share:.1%}" if per_share < 10 else "> 1000%"
                manifest_text = f"{manifest_share:.1%}" if manifest_share < 10 else "> 1000%"

                row += f"{per_text:>15}{manifest_text:>15}"

            if cycles:
                c = cycles.get(name)
                row += f"{c / (a.clock_mhz * 1000):>12.2f}ms" if c else f"{'not measured':>14}"

            print(row)

        print("\nWhat to notice")
        print("* Per-command mode sends one signature for every command.")
        print("* Manifest mode sends one signature plus one 32-byte hash per command.")
        print("* Manifest mode reduces signature transmission overhead, especially for larger command counts.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
