"""以人工標記的行號評 parser 的逐行偵測（ERROR 以上）。"""
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))
from logparser import classify  # noqa: E402


def numbers(field):
    return {int(x) for x in field.split(",") if x}


def main():
    totals = {}
    for row in (HERE / "labels.tsv").read_text(encoding="utf-8").splitlines()[1:]:
        name, error, ignore = row.split("\t")
        lines = (HERE / f"{name}.log").read_text(encoding="utf-8", errors="replace").split("\n")
        found = {n for n, line in enumerate(lines, 1) if classify(line) in ("FATAL", "ERROR")}
        found -= numbers(ignore)
        gold = numbers(error)
        t = totals.setdefault(name.split("/")[0], [0, 0, 0])
        t[0] += len(found & gold)
        t[1] += len(gold)
        t[2] += len(found - gold)
        if gold - found or found - gold:
            print(f"{name}: 漏抓 {sorted(gold - found)} 誤抓 {sorted(found - gold)}")
    for split, (hit, gold, false) in totals.items():
        print(f"{split}: 抓到 {hit}/{gold} 行，誤抓 {false} 行")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
