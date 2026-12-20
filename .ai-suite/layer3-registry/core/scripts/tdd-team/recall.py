"""Rank up to three local engineering notes with available source evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import re

from check_delivery import fields, read, require


def words(text):
    return set(re.findall(r"\w+", text.casefold()))


def capture(bank, draft):
    require(bank.parent.resolve() == draft.parent.resolve(), "Keep draft and bank together")
    entries = read(draft)
    for key, row in entries.items():
        fields(key, row, "rule applies invalid_if source")
        source = (bank.parent / row["source"]).resolve()
        require(not Path(row["source"]).is_absolute() and source.is_relative_to(bank.parent.resolve())
                and source.is_file() and source.stat().st_size and not source.samefile(draft),
                f"{key}: supply independent local evidence")
        row["digest"] = hashlib.sha256(source.read_bytes()).hexdigest()
    with bank.open("x", encoding="utf-8") as stream:
        json.dump(entries, stream, indent=2)
    return dict(status="CAPTURED", count=len(entries))


def recall(bank, query, conflicts):
    terms = words(query)
    phrase = " ".join(re.findall(r"\w+", query.casefold()))
    require(terms, "Supply a symptom or component")
    base = bank.resolve().parent
    ranked = []
    for key, row in read(bank).items():
        fields(key, row, "rule applies invalid_if source")
        score = len(terms & words(f"{key} {row['rule']} {row['applies']}"))
        if not score:
            continue
        source = (base / row["source"]).resolve()
        if (Path(row["source"]).is_absolute() or not source.is_relative_to(base)
                or not source.is_file() or not source.stat().st_size or source.samefile(bank)):
            continue
        if "digest" in row and hashlib.sha256(source.read_bytes()).hexdigest() != row["digest"]:
            continue
        exclusion = " ".join(re.findall(r"\w+", row["invalid_if"].casefold()))
        if exclusion and f" {exclusion} " in f" {phrase} ":
            conflicts.append(dict(id=key, invalid_if=row["invalid_if"]))
            continue
        ranked.append((-score, key, dict(id=key, rule=row["rule"], applies=row["applies"],
                                         invalid_if=row["invalid_if"], source=row["source"])))
    unique = {}
    for _, _, item in sorted(ranked):
        signature = tuple(" ".join(item[k].split()) for k in ("rule", "applies", "invalid_if"))
        unique.setdefault(signature, item)
    return list(unique.values())[:3]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bank_or_query")
    parser.add_argument("query", nargs="?")
    parser.add_argument("--capture", type=Path)
    args = parser.parse_args()
    try:
        if args.capture:
            require(args.query is None, "Supply only the new bank path and --capture draft")
            result = capture(Path(args.bank_or_query), args.capture)
        else:
            builtin = args.query is None
            bank = Path(__file__).with_name("engineering_notes.json") if builtin else Path(args.bank_or_query)
            conflicts = []
            matches = recall(bank, args.bank_or_query if builtin else args.query, conflicts)
            result = dict(status="CANDIDATES", matches=matches, conflicts=conflicts[:3])
        print(json.dumps(result))
    except (ValueError, OSError, RuntimeError) as error:
        print(json.dumps(dict(status="BLOCKED", reason=str(error))))
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
