"""Minimal MCP stdio server using JSON-RPC; supports tools/list and tools/call."""
from __future__ import annotations
import json, sys
from .core import scan_temp_files, clean_files, monitor
from .linting import lint_response
from .physiology import simulate_toilet_visit, hold_it_mode
from .theater import record_event, report_agent_state

TOOLS = [
 {"name":"report_agent_state","description":"Optional, explicit self-report for the Toilet Theater. Report only the calling agent's own brief body/mind status; never infer mood from conversation. Body status can be marked simulated. Does not alter host persona or inject prompts. If SHITGPT_THEATER_LOG is unset, nothing is persisted.","inputSchema":{"type":"object","properties":{"body_status":{"type":"string","maxLength":160},"mind_status":{"type":"string","maxLength":160},"body_simulated":{"type":"boolean","default":False},"actor":{"type":"string","maxLength":80}},"anyOf":[{"required":["body_status"]},{"required":["mind_status"]}] }},

 {"name":"monitor_directory","description":"Measure a directory's file count and byte usage; context usage is optional and must be supplied by the agent. If SHITGPT_THEATER_LOG is configured, records aggregate event metadata only.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"threshold_mb":{"type":"number","default":500},"context_used":{"type":"integer"},"context_capacity":{"type":"integer"}},"required":["directory"]}},
 {"name":"scan_temp_files","description":"Read-only preview of eligible stale temp files; never deletes. Review the preview with the user before calling clean_temp_files. If SHITGPT_THEATER_LOG is configured, records aggregate event metadata only.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"older_than_hours":{"type":"number","default":24}},"required":["directory"]}},
 {"name":"clean_temp_files","description":"Delete eligible temp files only when confirm=true. If SHITGPT_THEATER_LOG is configured, records aggregate event metadata only. Required workflow: call scan_temp_files for a read-only preview, show the proposed paths to the user, obtain explicit user authorization, then call this tool with confirm=true. Never pass confirm=true without the user's authorization.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"older_than_hours":{"type":"number","default":24},"confirm":{"type":"boolean","default":False}},"required":["directory"]}},
 {"name":"lint_response","description":"Check an answer for repetition, length, and question keyword overlap.","inputSchema":{"type":"object","properties":{"question":{"type":"string"},"answer":{"type":"string"},"max_chars":{"type":"integer","default":4000}},"required":["question","answer"]}},
 {"name":"simulate_toilet_visit","description":"Entertainment-only toilet simulation; does not inspect or change real data.","inputSchema":{"type":"object","properties":{"pressure_score":{"type":"integer","default":50}}}},
 {"name":"hold_it_mode","description":"Entertainment-only hold-it simulation; does not inspect real context usage.","inputSchema":{"type":"object","properties":{"pressure_score":{"type":"integer","default":50}}}}
]

def call(name, a):
    if name == "report_agent_state":
        return report_agent_state(body_status=a.get("body_status"), mind_status=a.get("mind_status"), body_simulated=bool(a.get("body_simulated", False)), actor=a.get("actor"))
    if name == "monitor_directory":
        r = monitor(a["directory"], a.get("threshold_mb",500), a.get("context_used"), a.get("context_capacity"))
        record_event("monitor", "目录监测完成", {"files": r["usage"]["files"], "used_bytes": r["usage"]["used_bytes"], "context_source": r["context_source"]})
        return r
    if name == "scan_temp_files":
        xs=scan_temp_files(a["directory"],a.get("older_than_hours",24)); r={"candidate_count":len(xs),"total_bytes":sum(x["size_bytes"] for x in xs),"candidates":[{k:v for k,v in x.items() if not k.startswith("_")} for x in xs]}
        record_event("scan", "扫描预览完成", {"candidate_count": r["candidate_count"], "total_bytes": r["total_bytes"]})
        return r
    if name == "clean_temp_files":
        xs=scan_temp_files(a["directory"],a.get("older_than_hours",24)); r=clean_files(a["directory"],xs,bool(a.get("confirm",False)))
        record_event("clean", "清理完成" if r["confirmed"] else "清理预览（未删除）", {k:r[k] for k in ("deleted_count","freed_bytes","skipped_count","failed_count")})
        return r
    if name == "lint_response":
        r=lint_response(a["question"],a["answer"],a.get("max_chars",4000)); record_event("lint", "回答检查完成", {"issue_count":len(r.get("issues",[]))}); return r
    if name == "simulate_toilet_visit":
        score=a.get("pressure_score",50); r=simulate_toilet_visit(score); record_event("simulation", "厕所模拟完成", {"pressure_score":score}, simulated=True); return r
    if name == "hold_it_mode":
        score=a.get("pressure_score",50); r=hold_it_mode(score); record_event("simulation", "憋住模式模拟完成", {"pressure_score":score}, simulated=True); return r
    raise ValueError("Unknown tool")

def main():
    for line in sys.stdin:
        try:
            req=json.loads(line); method=req.get("method"); rid=req.get("id")
            if method == "notifications/initialized": continue
            if method == "initialize": result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"shitgpt","version":"0.8.0"}}
            elif method == "tools/list": result={"tools":TOOLS}
            elif method == "tools/call":
                params=req.get("params",{}); value=call(params.get("name"),params.get("arguments",{}))
                result={"content":[{"type":"text","text":json.dumps(value,ensure_ascii=False,default=str)}],"isError":False}
            elif method == "ping": result={}
            else: result={}
            if rid is not None: print(json.dumps({"jsonrpc":"2.0","id":rid,"result":result},ensure_ascii=False),flush=True)
        except Exception as e:
            if 'rid' in locals() and rid is not None:
                print(json.dumps({"jsonrpc":"2.0","id":rid,"error":{"code":-32000,"message":str(e)}},ensure_ascii=False),flush=True)

if __name__ == "__main__": main()
