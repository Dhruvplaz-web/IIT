"""Unit test runner replaying starter cases word-by-word through the tracker."""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from parsing import Tracker  # noqa: E402

CONFIG = {
    "cases_path": ROOT / "tests" / "cases.jsonl",
    "slot_keys": ("category", "colour", "size", "brand", "max_price"),
}


def load_cases(path: Path):
    with path.open(encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]


def main() -> int:
    cases = load_cases(CONFIG["cases_path"])
    passed = 0
    for case in cases:
        tracker = Tracker()
        state = None
        for word in case["words"]:
            state = tracker.update(word)
        assert state is not None, f"{case['id']}: tracker returned None"
        got = {k: state["slots"][k][0] for k in CONFIG["slot_keys"]}
        expected = case["filters"]
        ok = all(
            (got[k] == expected[k])
            if isinstance(expected[k], int) or expected[k] is None or got[k] is None
            else str(got[k]).lower() == str(expected[k]).lower()
            for k in CONFIG["slot_keys"]
        )
        if ok:
            passed += 1
            print(f"[PASS] {case['id']} ({case['name']})")
        else:
            print(f"[FAIL] {case['id']} ({case['name']})")
            print(f"       expected: {expected}")
            print(f"       got:      {got}")
    print(f"\nPassed {passed}/{len(cases)} cases")
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    raise SystemExit(main())
