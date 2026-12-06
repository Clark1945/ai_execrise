"""用真實工具訊息評檢索：query 是 parser 抓到的訊息，和 diagnose.py 的行為相同。

需要 Ollama 和已建好的索引。retrieval.tsv 沒列到的問題不計分。
"""
import pathlib
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent.parent))
import rag  # noqa: E402
from logparser import parse_file  # noqa: E402


def main():
    # --check 加上模型的相關性判斷，和 diagnose.py 的行為相同
    search = rag.relevant_hits if "--check" in sys.argv else rag.retrieve
    totals = {}
    for row in (HERE / "retrieval.tsv").read_text(encoding="utf-8").splitlines():
        name, line, expected = row.split("\t")
        issues = {i.first_line: i for i in parse_file(HERE / f"{name}.log")}
        hits = [(sim, doc.splitlines()[0].strip())
                for sim, doc in search(issues[int(line)].message)]
        t = totals.setdefault(name.split("/")[0], [0, 0, 0, 0, 0])
        if expected == "NONE":
            ok = not hits
            t[3] += ok
            t[4] += 1
        else:
            wanted = set(expected.split("|"))
            ok = bool(hits) and hits[0][1] in wanted
            t[0] += ok
            t[1] += any(title in wanted for _, title in hits)
            t[2] += 1
        if not ok:
            got = f"{hits[0][1]} {hits[0][0]:.3f}" if hits else "沒有任何條目過門檻"
            print(f"錯: {name}:{line} 預期 {expected} -> {got}")
    for split, (top1, top3, known, rejected, unknown) in totals.items():
        print(f"{split}: top1 {top1}/{known} | top3 {top3}/{known} | 正確拒答 {rejected}/{unknown}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
