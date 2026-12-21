"""Privacy-conscious event journal and local Toilet Theater dashboard."""
from __future__ import annotations
import html
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def journal_path() -> Path | None:
    raw = os.environ.get("SHITGPT_THEATER_LOG", "").strip()
    return Path(raw).expanduser() if raw else None


def record_event(event_type: str, summary: str, details: dict[str, Any] | None = None,
                 *, actor: str | None = None, simulated: bool = False) -> None:
    """Append metadata only when the user explicitly configures a journal path."""
    target = journal_path()
    if target is None:
        return
    safe_details = details or {}
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": event_type,
        "actor": actor or os.environ.get("SHITGPT_ACTOR", "Agent"),
        "summary": summary,
        "details": safe_details,
        "simulated": bool(simulated),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False, separators=(",", ":")) + "\n")


def read_events(path: str | Path) -> list[dict[str, Any]]:
    target = Path(path).expanduser()
    if not target.exists():
        return []
    events = []
    with target.open("r", encoding="utf-8") as f:
        for line in f:
            try:
                item = json.loads(line)
                if isinstance(item, dict) and {"timestamp", "type", "summary"} <= item.keys():
                    events.append(item)
            except (json.JSONDecodeError, TypeError):
                continue
    return events


def render_dashboard(events: list[dict[str, Any]]) -> str:
    """Render a self-contained local HTML dashboard; no network or external assets."""
    cards = []
    for event in reversed(events[-250:]):
        details = event.get("details") or {}
        details_html = "".join(
            f'<span class="chip">{html.escape(str(k))}: {html.escape(str(v))}</span>'
            for k, v in details.items() if v is not None and isinstance(v, (str, int, float, bool))
        )
        sim = bool(event.get("simulated"))
        label = "模拟演绎" if sim else "真实事件"
        cards.append(
            '<article class="event"><div class="meta"><span>'
            + html.escape(str(event.get("actor", "Agent")))
            + '</span><time>' + html.escape(str(event.get("timestamp", "")))
            + '</time><span class="tag ' + ("sim" if sim else "real") + '">' + label
            + '</span></div><h2>' + html.escape(str(event.get("summary", "")))
            + '</h2><div class="chips">' + details_html + '</div></article>'
        )
    feed = "\n".join(cards) if cards else '<p class="empty">目前没有记录。让 Agent 完成一次工作，剧场就会亮灯。</p>'
    real_count = sum(1 for e in events if not e.get("simulated"))
    sim_count = sum(1 for e in events if e.get("simulated"))
    return '''<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>SHITGPT · Toilet Theater</title>
<style>
:root{color-scheme:dark;--bg:#111512;--panel:#1b241e;--line:#344238;--ink:#edf5ee;--muted:#a6b4a8;--green:#a5e2ae;--yellow:#f0cf83}*{box-sizing:border-box}body{margin:0;background:radial-gradient(circle at 15% 0,#26382a 0,transparent 38%),var(--bg);color:var(--ink);font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}.wrap{max-width:900px;margin:auto;padding:28px 18px 64px}.hero{padding:26px;border:1px solid var(--line);border-radius:22px;background:#1b241eea}.eyebrow{color:var(--green);font-weight:700;letter-spacing:.12em;font-size:12px}.hero h1{font-size:clamp(30px,7vw,48px);margin:8px 0}.hero p{color:var(--muted);margin:0}.stats{display:flex;gap:12px;flex-wrap:wrap;margin-top:22px}.stat{background:#111a14;border:1px solid var(--line);border-radius:14px;padding:10px 16px;min-width:130px}.stat b{display:block;font-size:25px}.stat span{color:var(--muted);font-size:12px}.section{display:flex;align-items:center;justify-content:space-between;margin:30px 2px 12px}.section h2{font-size:18px;margin:0}.event{padding:17px 18px;margin:12px 0;background:var(--panel);border:1px solid var(--line);border-radius:16px}.meta{display:flex;gap:12px;align-items:center;flex-wrap:wrap;color:var(--muted);font-size:12px}.meta time{margin-left:auto}.tag{border-radius:999px;padding:2px 9px;font-size:11px}.real{background:#203b28;color:var(--green)}.sim{background:#40351f;color:var(--yellow)}.event h2{font-size:17px;margin:10px 0}.chips{display:flex;gap:7px;flex-wrap:wrap}.chip{background:#101813;border:1px solid #344238;color:#c5d3c7;border-radius:8px;padding:3px 8px;font-size:12px}.empty{padding:25px;text-align:center;color:var(--muted);border:1px dashed var(--line);border-radius:16px}.foot{margin-top:28px;color:var(--muted);font-size:12px;text-align:center}
</style></head><body><main class="wrap"><header class="hero"><div class="eyebrow">SHITGPT · PUBLIC RESTROOM / PRIVATE THEATER</div><h1>🚽 Toilet Theater</h1><p>这里展示实际记录的工作事件，以及明确标记的模拟演绎。老板可以围观，但不必亲自通渠。</p><div class="stats"><div class="stat"><b>''' + str(real_count) + '''</b><span>真实事件</span></div><div class="stat"><b>''' + str(sim_count) + '''</b><span>模拟演绎</span></div><div class="stat"><b>''' + str(len(events)) + '''</b><span>全部记录</span></div></div></header><div class="section"><h2>🧻 工作现场</h2><span style="color:var(--muted);font-size:12px">最近 250 条 · 新记录重新生成页面后显示</span></div>''' + feed + '''<footer class="foot">业主：&lt;owner&gt; · 维护委员会：&lt;maintainers&gt;<br>只记录操作元数据，不记录文件内容或完整路径。剧场不会伪造后台活动。</footer></main></body></html>'''


def build_dashboard(journal: str | Path, output: str | Path) -> dict[str, Any]:
    events = read_events(journal)
    destination = Path(output).expanduser()
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(render_dashboard(events), encoding="utf-8")
    return {"output": str(destination), "event_count": len(events),
            "real_event_count": sum(not e.get("simulated") for e in events),
            "simulated_event_count": sum(bool(e.get("simulated")) for e in events)}
