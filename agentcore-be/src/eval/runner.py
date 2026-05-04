from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def score_item(item: dict[str, Any], response: dict[str, Any]) -> dict[str, Any]:
    narrative = str(response.get("narrative") or "").lower()
    citations = response.get("grounding_citations") or []
    cards = response.get("cards") or {}
    venues = cards.get("venues") or []

    missing = [
        expected
        for expected in item.get("must_contain", [])
        if str(expected).lower() not in narrative
    ]
    forbidden = {str(value) for value in item.get("forbidden_venue_ids", [])}
    hallucinated_ids = [venue.get("id") for venue in venues if str(venue.get("id")) in forbidden]

    passed = bool(citations) and not missing and not hallucinated_ids
    return {
        "passed": passed,
        "missing": missing,
        "hallucinated_venue_ids": hallucinated_ids,
        "grounding_count": len(citations),
    }


def load_jsonl(path: Path, quick: bool = False) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    if not path.exists():
        return items
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            items.append(json.loads(line))
        if quick and len(items) >= 5:
            break
    return items


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default="eval/golden.jsonl")
    parser.add_argument("--quick", action="store_true")
    args = parser.parse_args()
    items = load_jsonl(Path(args.golden), quick=args.quick)
    print(json.dumps({"items": len(items), "note": "Wire real orchestrator invocation before final KPI sign-off."}))


if __name__ == "__main__":
    main()

