"""把 log 檔解析成「歸併後的問題清單」。只用標準函式庫。"""
import json
import re
import sys
from dataclasses import asdict, dataclass

# 由嚴重到輕微，一行只取第一個符合的等級
LEVELS = [
    ("FATAL", re.compile(r"\b(fatal|panic|segmentation fault|core dumped)\b", re.I)),
    ("ERROR", re.compile(
        r"\b(errors?|failed|failures?|exceptions?|denied|refused|killed)\b"
        r"|\w+(Error|Exception)\b|no space left|out of memory|cannot "
        r"|could ?n['o]t |unable to |no such file|\bmismatch|\bdo(es)? not match", re.I)),
    ("WARNING", re.compile(r"\bwarn(ing)?\b", re.I)),
]
# 「0 errors」「errors: 0」是成功的統計行，不是錯誤
ZERO_COUNT = re.compile(
    r"\b(0|no) (errors?|warnings?|failures?)\b|\b(errors?|warnings?|failures?)\s*[:=]\s*0\b", re.I)
TIMESTAMP = re.compile(r"^\W*(\d{4}[-/]\d\d[-/]\d\d[ T])?\d\d:\d\d:\d\d([.,]\d+)?\W*")


@dataclass
class Issue:
    level: str
    message: str        # 第一次出現的原文
    count: int
    first_line: int     # 行號從 1 起算
    last_line: int
    context: list


def classify(line):
    cleaned = ZERO_COUNT.sub("", line)
    for level, pattern in LEVELS:
        if pattern.search(cleaned):
            return level
    return None


def signature(line):
    """拿掉時間、位址、路徑、數字，讓同一類訊息得到相同的 key。"""
    s = TIMESTAMP.sub("", line.strip())
    s = re.sub(r"0x[0-9a-fA-F]+", "<hex>", s)
    s = re.sub(r"(?<![\w<])(/[\w.\-]+)+/?", "<path>", s)
    s = re.sub(r"\d+", "<n>", s)
    return s


def parse(lines, before=2, after=3, min_level="ERROR"):
    order = [name for name, _ in LEVELS]
    wanted = set(order[: order.index(min_level) + 1])
    lines = [l.rstrip("\r\n") for l in lines]
    issues = {}
    for i, line in enumerate(lines):
        level = classify(line)
        if level not in wanted:
            continue
        key = (level, signature(line))
        if key in issues:
            issues[key].count += 1
            issues[key].last_line = i + 1
        else:
            issues[key] = Issue(level, line.strip(), 1, i + 1, i + 1,
                                lines[max(0, i - before): i + after + 1])
    return sorted(issues.values(), key=lambda x: (order.index(x.level), x.first_line))


def parse_file(path, **kwargs):
    with open(path, encoding="utf-8", errors="replace") as f:
        return parse(f, **kwargs)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps([asdict(i) for i in parse_file(sys.argv[1])], ensure_ascii=False, indent=2))
