"""Minimal MCP stdio server using JSON-RPC; supports tools/list and tools/call."""
from __future__ import annotations
import json, sys
from .core import scan_temp_files, clean_files, monitor
from .linting import lint_response
from .physiology import simulate_toilet_visit, hold_it_mode

TOOLS = [
 {"name":"monitor_directory","description":"Measure a directory's file count and byte usage; context usage is optional and must be supplied by the agent.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"threshold_mb":{"type":"number","default":500},"context_used":{"type":"integer"},"context_capacity":{"type":"integer"}},"required":["directory"]}},
 {"name":"scan_temp_files","description":"Read-only preview of eligible stale temp files; never deletes. Review the preview with the user before calling clean_temp_files.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"older_than_hours":{"type":"number","default":24}},"required":["directory"]}},
 {"name":"clean_temp_files","description":"Delete eligible temp files only when confirm=true. Required workflow: call scan_temp_files for a read-only preview, show the proposed paths to the user, obtain explicit user authorization, then call this tool with confirm=true. Never pass confirm=true without the user's authorization.","inputSchema":{"type":"object","properties":{"directory":{"type":"string"},"older_than_hours":{"type":"number","default":24},"confirm":{"type":"boolean","default":False}},"required":["directory"]}},
 {"name":"lint_response","description":"Check an answer for repetition, length, and question keyword overlap.","inputSchema":{"type":"object","properties":{"question":{"type":"string"},"answer":{"type":"string"},"max_chars":{"type":"integer","default":4000}},"required":["question","answer"]}},
 {"name":"simulate_toilet_visit","description":"Entertainment-only toilet simulation; does not inspect or change real data.","inputSchema":{"type":"object","properties":{"pressure_score":{"type":"integer","default":50}}}},
 {"name":"hold_it_mode","description":"Entertainment-only hold-it simulation; does not inspect real context usage.","inputSchema":{"type":"object","properties":{"pressure_score":{"type":"integer","default":50}}}}
]

def call(name, a):
    if name == "monitor_directory": return monitor(a["directory"], a.get("threshold_mb",500), a.get("context_used"), a.get("context_capacity"))
    if name == "scan_temp_files":
        xs=scan_temp_files(a["directory"],a.get("older_than_hours",24)); return {"candidate_count":len(xs),"total_bytes":sum(x["size_bytes"] for x in xs),"candidates":[{k:v for k,v in x.items() if not k.startswith("_")} for x in xs]}
    if name == "clean_temp_files":
        xs=scan_temp_files(a["directory"],a.get("older_than_hours",24)); return clean_files(a["directory"],xs,bool(a.get("confirm",False)))
    if name == "lint_response": return lint_response(a["question"],a["answer"],a.get("max_chars",4000))
    if name == "simulate_toilet_visit": return simulate_toilet_visit(a.get("pressure_score",50))
    if name == "hold_it_mode": return hold_it_mode(a.get("pressure_score",50))
    raise ValueError("Unknown tool")

def main():
    for line in sys.stdin:
        try:
            req=json.loads(line); method=req.get("method"); rid=req.get("id")
            if method == "notifications/initialized": continue
            if method == "initialize": result={"protocolVersion":"2024-11-05","capabilities":{"tools":{}},"serverInfo":{"name":"shitgpt","version":"0.6.1"}}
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
