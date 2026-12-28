"""Build point-in-time evidence packets and audit agent citations offline."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path


def timestamp(text):
    if not isinstance(text, str):
        raise ValueError("Expected ISO timestamp")
    dt = datetime.fromisoformat(text.removesuffix("Z") + ("+00:00" if text.endswith("Z") else ""))
    if dt.utcoffset() is None:
        raise ValueError("Include timezone, e.g. 2025-01-01T12:00:00Z")
    return dt.astimezone(timezone.utc)


def snapshot(records, cutoff):
    instant = timestamp(cutoff)
    seen = set()
    latest = {}
    if not isinstance(records, list):
        raise ValueError("Expected a JSON array")
    for row in records:
        fields = ("id", "key", "published_at", "text", "source")
        if not isinstance(row, dict) or not all(isinstance(row.get(k), str) and row[k].strip() for k in fields):
            raise ValueError(f"Each record requires nonempty strings for {fields}")
        if row["id"] in seen:
            raise ValueError("Duplicate evidence ID")
        seen.add(row["id"])
        when = timestamp(row["published_at"])
        if when > instant:
            continue
        key = row["key"]
        if key not in latest or when > latest[key][0]:
            latest[key] = (when, [row])
        elif when == latest[key][0]:
            latest[key][1].append(row)
    visible = []
    for key in sorted(latest):
        _, versions = latest[key]
        if len(versions) != 1:
            raise ValueError(f"Ambiguous latest revision for {key}")
        visible.append({k: versions[0][k] for k in fields})
    return {"as_of": instant.isoformat(), "evidence": visible,
            "instruction": "Use only the supplied evidence. Cite IDs for each claim. Abstain if insufficient."}


def audit(records, cutoff, claims):
    packet = snapshot(records, cutoff)
    allowed = {item["id"] for item in packet["evidence"]}
    all_times = {row["id"]: timestamp(row["published_at"]) for row in records}
    instant = timestamp(cutoff)
    if not isinstance(claims, list):
        raise ValueError("Expected a list of claims")
    results = []
    for claim in claims:
        if not isinstance(claim, dict) or not isinstance(claim.get("text"), str) or not claim["text"].strip():
            raise ValueError("Missing claim text")
        ids = claim.get("citations", [])
        if not isinstance(ids, list) or not all(isinstance(i, str) for i in ids):
            raise ValueError("Expected a list of citation IDs")
        checks = {}
        for ref in ids:
            if ref not in all_times:
                checks[ref] = "unknown"
            elif all_times[ref] > instant:
                checks[ref] = "future"
            elif ref not in allowed:
                checks[ref] = "superseded"
            else:
                checks[ref] = "visible"
        status = "uncited" if not ids else ("visible" if set(checks.values()) == {"visible"} else "review")
        results.append(dict(text=claim["text"], status=status, citations=checks))
    return dict(as_of=packet["as_of"], claims=results,
                future_claims=sum("future" in r["citations"].values() for r in results),
                flagged=sum(r["status"] != "visible" for r in results))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("records", type=Path)
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--claims", type=Path, help="Audit agent output instead of creating a packet")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args(argv)
    try:
        records = json.loads(args.records.read_text(encoding="utf-8-sig"))
        if args.claims:
            claims = json.loads(args.claims.read_text(encoding="utf-8-sig"))
            result = audit(records, args.as_of, claims)
        else:
            result = snapshot(records, args.as_of)
        content = json.dumps(result, indent=2)
        if args.out:
            if args.out.resolve() in {p.resolve() for p in (args.records, args.claims) if p}:
                parser.error("Output must differ from inputs")
            args.out.parent.mkdir(parents=True, exist_ok=True)
            args.out.write_text(content + "\n", encoding="utf8")
        else:
            print(content)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
