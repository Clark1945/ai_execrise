"""檢索評測。dev 用來選 MIN_SIM，test 只用來回報成績。"""
import sys

import rag


def load(split):
    with open("eval/cases.tsv", encoding="utf-8") as f:
        rows = [line.rstrip("\n").split("\t") for line in f if line.strip()]
    return [(expected, query) for s, expected, query in rows if s == split]


def run(cases):
    threshold, rag.MIN_SIM = rag.MIN_SIM, -1.0  # 先拿原始分數，門檻在下面套用
    try:
        return [(e, q, [(s, d.splitlines()[0].strip()) for s, d in rag.retrieve(q)])
                for e, q in cases]
    finally:
        rag.MIN_SIM = threshold


def score(results, threshold):
    top1 = top3 = rejected = known = unknown = 0
    for expected, _, hits in results:
        titles = [t for s, t in hits if s >= threshold]
        if expected == "NONE":
            unknown += 1
            rejected += not titles
        else:
            known += 1
            top1 += titles[:1] == [expected]
            top3 += expected in titles
    return top1, top3, known, rejected, unknown


def show(label, results, threshold):
    top1, top3, known, rejected, unknown = score(results, threshold)
    print(f"{label} 門檻 {threshold:.2f} | top1 {top1}/{known} | top3 {top3}/{known} | 正確拒答 {rejected}/{unknown}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    dev, test = run(load("dev")), run(load("test"))
    for t in (0.40, 0.45, 0.50, 0.52, 0.54, 0.56, 0.58, 0.60):
        show("dev ", dev, t)
    print()
    show("test", test, rag.MIN_SIM)
    for expected, query, hits in test:
        top_sim, top = hits[0]
        passed = top_sim >= rag.MIN_SIM
        if (expected == "NONE" and passed) or (expected != "NONE" and (top != expected or not passed)):
            print(f"  錯: {query}\n      預期 {expected}，最高 {top} {top_sim:.3f}")
