"""用法: python diagnose.py run.log [-o report.md] [--no-llm]"""
import argparse
import pathlib
import sys

from logparser import parse_file


def title_of(chunk):
    return chunk.splitlines()[0].strip()


def refs(hits):
    return "、".join(f"{title_of(doc)}（{sim:.2f}）" for sim, doc in hits)


def build_report(name, issues, answer=None, max_issues=5):
    """answer(question, query) -> (文字, 採用的條目, 未確認的條目)；None 代表只做解析。

    條目是 (相似度, chunk)。
    """
    out = [f"# Log 診斷報告：{name}", ""]
    if not issues:
        return "\n".join(out + ["沒有偵測到符合條件的問題。", ""])
    shown = issues[:max_issues]
    out += [f"共 {len(issues)} 類問題，列出前 {len(shown)} 類。", ""]
    for n, issue in enumerate(shown, 1):
        out += [f"## {n}. [{issue.level}] 第 {issue.first_line} 行，出現 {issue.count} 次", ""]
        if issue.count > 1:
            out += [f"最後一次在第 {issue.last_line} 行。", ""]
        context = "\n".join(issue.context)
        out += ["````text", context, "````", ""]
        if answer is None:
            continue
        question = f"以下 Log 的問題原因與處理方式？\n重點訊息：{issue.message}\n前後文：\n{context}"
        text, hits, unconfirmed = answer(question, issue.message)
        out += ["### 診斷（模型產生，請自行查證）", "", text.strip(), ""]
        if hits:
            out += [f"參考知識：{refs(hits)}", ""]
        if unconfirmed:
            out += [f"可能相關（未確認，未用於上面的診斷）：{refs(unconfirmed)}", ""]
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="解析 log 並用地端知識庫診斷")
    ap.add_argument("logfile")
    ap.add_argument("-o", "--output", help="報告輸出檔，預設印到畫面")
    ap.add_argument("--no-llm", action="store_true", help="只解析，不需要 Ollama")
    ap.add_argument("--warnings", action="store_true", help="連 WARNING 一起列")
    ap.add_argument("--max-issues", type=int, default=5)
    args = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")

    if not pathlib.Path(args.logfile).is_file():
        ap.error(f"找不到檔案: {args.logfile}")
    issues = parse_file(args.logfile, min_level="WARNING" if args.warnings else "ERROR")

    answer = None
    if not args.no_llm:
        from rag import answer  # 延後載入，--no-llm 時不需要 chromadb

    try:
        report = build_report(pathlib.Path(args.logfile).name, issues, answer, args.max_issues)
    except Exception as e:
        sys.exit(f"診斷失敗: {e}\n請確認 Ollama 已啟動、已執行 build_index.py，或改用 --no-llm。")

    if args.output:
        pathlib.Path(args.output).write_text(report, encoding="utf-8")
        print(f"報告已寫入 {args.output}")
    else:
        print(report)


if __name__ == "__main__":
    main()
