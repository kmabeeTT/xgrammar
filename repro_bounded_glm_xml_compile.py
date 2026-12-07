"""Compile time of a glm_xml tool-call structural tag whose argument is a length-bounded string."""
import importlib.metadata
import json
import statistics
import sys
import time

import transformers
import xgrammar as xgr

tok = transformers.AutoTokenizer.from_pretrained(sys.argv[1] if len(sys.argv) > 1 else "zai-org/GLM-5.3-Flash")
info = xgr.TokenizerInfo.from_huggingface(tok, vocab_size=154880)
print(f"xgrammar {importlib.metadata.version('xgrammar')}")


CTL = ["<tool_call>", "</tool_call>", "<arg_key>", "</arg_key>", "<arg_value>", "</arg_value>"]


def tag(string_schema):
    """GLM tool calling as a serving engine sends it: free text, then calls triggered by <tool_call>."""
    schema = {"type": "object", "properties": {"code": string_schema}, "required": ["code"], "additionalProperties": False}
    call = {"type": "tag", "begin": "<tool_call>set_code",
            "content": {"type": "json_schema", "json_schema": schema, "style": "glm_xml"}, "end": "</tool_call>"}
    return json.dumps({"type": "structural_tag", "format": {"type": "sequence", "elements": [
        {"type": "tag", "begin": "", "content": {"type": "any_text", "excludes": CTL}, "end": "</think>"},
        {"type": "triggered_tags", "triggers": ["<tool_call>"], "tags": [call],
         "excludes": ["<think>", "</think>"] + CTL[1:], "at_least_one": False, "stop_after_first": False}]}})


for threads in (1, 8):
    print(f"max_threads={threads}")
    for name, s in {"no bounds": {"type": "string"}, "minLength 5": {"type": "string", "minLength": 5},
                    "maxLength 6": {"type": "string", "maxLength": 6},
                    "minLength 5, maxLength 6": {"type": "string", "minLength": 5, "maxLength": 6},
                    "maxLength 256": {"type": "string", "maxLength": 256}}.items():
        times = []
        for _ in range(3):
            comp = xgr.GrammarCompiler(info, max_threads=threads, cache_enabled=False)
            t0 = time.perf_counter()
            comp.compile_structural_tag(tag(s))
            times.append((time.perf_counter() - t0) * 1e3)
        print(f"  {name:26s} {statistics.median(times):8.1f} ms")
