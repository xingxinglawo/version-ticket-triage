import argparse
from pathlib import Path
from triage import main


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="本地售后知识库分诊")
    for name in ("product","version","symptom","topic-hint"):
        parser.add_argument("--"+name, default="")
    parser.add_argument("--report", type=Path)
    parser.add_argument("--out", type=Path, help="将交接单写入指定文件")
    args = parser.parse_args()
    result = main(args.product, args.version, args.symptom, args.topic_hint,
                  args.report.read_text(encoding="utf-8-sig") if args.report else "")
    print(result["handoff"])
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result["handoff"]+"\n", encoding="utf-8")

