from __future__ import annotations
import argparse, json
from pathlib import Path
from .core import scan_temp_files, clean_files, monitor, directory_usage
from .linting import lint_response
from .physiology import simulate_toilet_visit, hold_it_mode, health_score


def _print(data): print(json.dumps(data, ensure_ascii=False, indent=2, default=str))


def main(argv=None):
    p = argparse.ArgumentParser(prog="shitgpt", description="Less nonsense. Less clutter. Better digestion.")
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("scan", help="预览可清理的临时文件"); s.add_argument("directory"); s.add_argument("--older-than", type=float, default=24)
    c = sub.add_parser("clean", help="清理扫描到的临时文件"); c.add_argument("directory"); c.add_argument("--older-than", type=float, default=24); c.add_argument("--confirm", action="store_true", help="明确授权删除")
    m = sub.add_parser("monitor", help="监测目录占用和阈值"); m.add_argument("directory"); m.add_argument("--threshold-mb", type=float, default=500); m.add_argument("--context-used", type=int); m.add_argument("--context-capacity", type=int)
    l = sub.add_parser("lint", help="检查回答冗余"); l.add_argument("question"); l.add_argument("answer"); l.add_argument("--max-chars", type=int, default=4000)
    t = sub.add_parser("toilet-sim", help="模拟排便（不改动文件）"); t.add_argument("--pressure", type=int, default=50)
    h = sub.add_parser("hold-it", help="模拟憋住（不读取真实上下文）"); h.add_argument("--pressure", type=int, default=50)
    st = sub.add_parser("status", help="查看目录健康评分"); st.add_argument("directory"); st.add_argument("--threshold-mb", type=float, default=500); st.add_argument("--older-than", type=float, default=24)
    args = p.parse_args(argv)
    if args.cmd == "scan":
        items = scan_temp_files(args.directory, args.older_than)
        _print({"candidate_count": len(items), "total_bytes": sum(x["size_bytes"] for x in items), "candidates": [{k:v for k,v in x.items() if not k.startswith("_")} for x in items], "deletion_performed": False})
    elif args.cmd == "clean":
        items = scan_temp_files(args.directory, args.older_than)
        _print(clean_files(args.directory, items, confirm=args.confirm))
    elif args.cmd == "monitor": _print(monitor(args.directory, args.threshold_mb, args.context_used, args.context_capacity))
    elif args.cmd == "lint": _print(lint_response(args.question, args.answer, args.max_chars))
    elif args.cmd == "toilet-sim": _print(simulate_toilet_visit(args.pressure))
    elif args.cmd == "hold-it": _print(hold_it_mode(args.pressure))
    elif args.cmd == "status":
        u = directory_usage(args.directory)
        stale = scan_temp_files(args.directory, args.older_than)
        _print({"usage":u, "stale_file_count": len(stale), "health":health_score(u["used_bytes"], int(args.threshold_mb*1024**2), len(stale))})

if __name__ == "__main__": main()
