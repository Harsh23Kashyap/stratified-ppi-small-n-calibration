"""Pick the published form of StratPPI from a baseline comparison, by the rule in BASELINE_FIDELITY.md.

P if it is within tolerance; otherwise the variant within tolerance with the smallest largest
deviation; otherwise P. Prints the matching run_dev_check.py arguments on stdout and the
reason on stderr.
"""
import json
import sys

ARGS = {"P": [], "V-pool": [], "V-min2": ["--minimum", "2"], "V-ddof1": ["--ddof", "1", "--minimum", "2"], "V-noclip": ["--no-clip"]}


def largest(rec):
    return max(abs(c["deviation"]) for c in rec["checks"] if "deviation" in c)


def main():
    comparison = json.load(open(sys.argv[1]))
    if comparison["P"]["within_tolerance"]:
        chosen, why = "P", "P is within tolerance"
    else:
        passing = [c for c, rec in comparison.items() if rec["within_tolerance"]]
        if passing:
            chosen = min(passing, key=lambda c: largest(comparison[c]))
            why = f"P is outside tolerance; {chosen} is the passing variant with the smallest largest deviation"
        else:
            chosen, why = "P", "no configuration is within tolerance; the dev check uses P"
    print(" ".join(ARGS[chosen]))
    print(f"published form: {chosen} ({why})", file=sys.stderr)


if __name__ == "__main__":
    main()
