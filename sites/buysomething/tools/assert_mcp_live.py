#!/usr/bin/env python3
"""Post-deploy assertion for the live MCP server (called by deploy-buysomething.yml).

Takes the two JSON-RPC responses the self-check just fetched from production and asserts the three
things that make this server worth calling at all:
  1. the protocol answered (initialize echoes the requested protocol version);
  2. the fact-check still returns the dated verdict — if the $800 de minimis ever stops coming back
     "false since 2026-06-24", the machine face is feeding agents the superseded 2025 answer;
  3. nothing in the output carries an affiliate or tracking parameter.
Usage: assert_mcp_live.py initialize.json toolscall.json   |   --selftest
"""
import json
from pathlib import Path
import sys

REGISTRY_VERSION = json.loads((Path(__file__).resolve().parent.parent / "server.json").read_text())["version"]
TRACKERS = ["?tag=", "&tag=", "?ref=", "&ref=", "utm_", "amzn.to", "/dp/"]
EXPECTED_TOOL_COUNT = 12


def check(init_resp, call_resp, list_resp=None, compile_resp=None):
    """Pure: returns a list of problems (empty = ok)."""
    bad = []
    try:
        if init_resp["result"]["protocolVersion"] != "2025-06-18":
            bad.append("initialize returned protocolVersion %r" % init_resp["result"].get("protocolVersion"))
        if init_resp["result"]["serverInfo"]["version"] != REGISTRY_VERSION:
            bad.append(
                "initialize server version %r differs from Registry manifest %r"
                % (init_resp["result"]["serverInfo"].get("version"), REGISTRY_VERSION)
            )
    except Exception as e:
        bad.append("initialize response unusable: %s" % e)
    try:
        matched = call_resp["result"]["structuredContent"]["matched"]
        if not matched:
            bad.append("check_import_claim('under $800 is duty free') matched nothing — the dated record is not being served")
        elif "false since 2026-06-24" not in matched[0]["verdict"]:
            bad.append("de minimis verdict changed to %r" % matched[0]["verdict"])
        elif not matched[0].get("sources"):
            bad.append("verdict served without sources")
    except Exception as e:
        bad.append("tools/call response unusable: %s" % e)

    if list_resp is not None:
        try:
            tools = list_resp["result"]["tools"]
            names = [t.get("name") for t in tools if isinstance(t, dict)]
            if len(tools) != EXPECTED_TOOL_COUNT:
                bad.append("tools/list returned %d tools (expected %d)" % (len(tools), EXPECTED_TOOL_COUNT))
            if "compile_b2b_llms_pack" not in names:
                bad.append("tools/list missing compile_b2b_llms_pack")
            if "audit_supplier_sitemap" not in names:
                bad.append("tools/list missing audit_supplier_sitemap")
        except Exception as e:
            bad.append("tools/list response unusable: %s" % e)

    if compile_resp is not None:
        try:
            res = compile_resp["result"]
            sc = res["structuredContent"]
            if res.get("isError") is not False or sc.get("ok") is not True or sc.get("tier") != "free":
                bad.append("compile_b2b_llms_pack free-tier response did not succeed cleanly")
            elif sc.get("item_list_json_ld", {}).get("@type") != "ItemList":
                bad.append("compile_b2b_llms_pack missing ItemList JSON-LD")
            elif "hts.usitc.gov" not in sc.get("hts_disclaimer", ""):
                bad.append("compile_b2b_llms_pack missing hts.usitc.gov disclaimer")
            elif not sc.get("sources") or not sc.get("as_of"):
                bad.append("compile_b2b_llms_pack missing sources or as_of")
        except Exception as e:
            bad.append("compile_b2b_llms_pack response unusable: %s" % e)

    payloads = [init_resp, call_resp]
    if list_resp is not None:
        payloads.append(list_resp)
    if compile_resp is not None:
        payloads.append(compile_resp)
    blob = json.dumps(payloads)
    for t in TRACKERS:
        if t in blob:
            bad.append("affiliate/tracking marker in MCP output: %s" % t)
    return bad


def selftest():
    good_init = {"result": {"protocolVersion": "2025-06-18", "serverInfo": {"version": REGISTRY_VERSION}}}
    good_call = {"result": {"structuredContent": {"matched": [{"verdict": "false since 2026-06-24", "sources": ["https://www.federalregister.gov/x"]}]}}}
    good_list = {
        "result": {
            "tools": [{"name": "compile_b2b_llms_pack"}, {"name": "audit_supplier_sitemap"}]
            + [{"name": "tool_%d" % i} for i in range(EXPECTED_TOOL_COUNT - 2)]
        }
    }
    good_compile = {
        "result": {
            "isError": False,
            "structuredContent": {
                "ok": True,
                "tier": "free",
                "llms_txt": "# OEM Catalog",
                "item_list_json_ld": {"@type": "ItemList"},
                "hts_disclaimer": "Non-binding; confirm on https://hts.usitc.gov/",
                "as_of": "2026-09-16",
                "sources": ["https://www.federalregister.gov/x"],
            },
        }
    }
    assert check(good_init, good_call) == [], check(good_init, good_call)
    assert check(good_init, good_call, good_list) == [], check(good_init, good_call, good_list)
    assert check(good_init, good_call, good_list, good_compile) == [], check(good_init, good_call, good_list, good_compile)
    assert check({"result": {"protocolVersion": "1999-01-01"}}, good_call), "wrong protocol must fail"
    assert check({"result": {"protocolVersion": "2025-06-18", "serverInfo": {"version": "0.0.0"}}}, good_call), "version drift must fail"
    assert check(good_init, {"result": {"structuredContent": {"matched": []}}}), "empty verdict must fail"
    stale = {"result": {"structuredContent": {"matched": [{"verdict": "true, still $800", "sources": ["u"]}]}}}
    assert check(good_init, stale), "stale verdict must fail"
    dirty = {"result": {"structuredContent": {"matched": [{"verdict": "false since 2026-06-24", "sources": ["https://x?tag=foo-20"]}]}}}
    assert check(good_init, dirty), "tracking parameter must fail"
    dirty_ref = {"result": {"structuredContent": {"matched": [{"verdict": "false since 2026-06-24", "sources": ["https://x?ref=aff"]}]}}}
    assert check(good_init, dirty_ref), "ref parameter must fail"
    bad_list = {"result": {"tools": [{"name": "duty_stack_rules"}]}}
    assert check(good_init, good_call, bad_list), "wrong tool count must fail"
    bad_compile = {"result": {"isError": True, "structuredContent": {"ok": False}}}
    assert check(good_init, good_call, good_list, bad_compile), "failed compile_b2b_llms_pack must fail"
    print("assert_mcp_live selftest: OK")


def main(argv):
    if "--selftest" in argv:
        selftest()
        return 0
    if len(argv) < 3:
        print("::error::usage: assert_mcp_live.py initialize.json toolscall.json [toolslist.json] [compilecall.json]")
        return 2
    try:
        a = json.load(open(argv[1], encoding="utf-8"))
        b = json.load(open(argv[2], encoding="utf-8"))
        c = json.load(open(argv[3], encoding="utf-8")) if len(argv) >= 4 else None
        d = json.load(open(argv[4], encoding="utf-8")) if len(argv) >= 5 else None
    except Exception as e:
        print("::error::MCP self-check could not read responses: %s" % e)
        return 1
    bad = check(a, b, c, d)
    for x in bad:
        print("::error::MCP live: " + x)
    if bad:
        return 1
    print("OK    MCP live: initialize + check_import_claim($800 -> false since 2026-06-24) + tools verified, zero tracking params")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
