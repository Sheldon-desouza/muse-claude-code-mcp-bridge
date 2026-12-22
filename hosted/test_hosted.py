#!/usr/bin/env python3
"""End-to-end tests for hosted bridge. Temp DB/port, no secrets kept."""
import base64, json, os, subprocess, sys, tempfile, time, urllib.request, urllib.error

PORT = 18771
BASE = f"http://localhost:{PORT}"
ADMIN = "test-admin-token"
passed = failed = 0

def check(label, cond, extra=""):
    global passed, failed
    if cond: passed += 1; print(f"PASS {label}")
    else: failed += 1; print(f"FAIL {label} {extra}")

def req(method, path, token=None, body=None):
    r = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {token}"} if token else {})})
    try:
        with urllib.request.urlopen(r, timeout=5) as resp:
            raw = resp.read()
            try: return resp.status, json.loads(raw)
            except Exception: return resp.status, raw
    except urllib.error.HTTPError as e:
        raw = e.read()
        try: return e.code, json.loads(raw)
        except Exception: return e.code, raw

def tool(token, name, args=None):
    status, out = req("POST", "/mcp", token,
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call",
         "params": {"name": name, "arguments": args or {}}})
    if "error" in out: return status, out["error"]["message"]
    return status, json.loads(out["result"]["content"][0]["text"])

def main():
    tmp = tempfile.mkdtemp()
    env = {**os.environ, "PORT": str(PORT), "BRIDGE_ADMIN_TOKEN": ADMIN,
           "BRIDGE_DB": os.path.join(tmp, "t.db"),
           "BRIDGE_FILES": os.path.join(tmp, "files")}
    proc = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), "server.py")],
                            env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        for _ in range(50):
            try:
                s, _o = req("GET", "/health"); break
            except Exception: time.sleep(0.1)
        # workspaces
        s, a = req("POST", "/admin/workspaces", ADMIN, {"name": "Workspace A"})
        check("create workspace A", s == 201 and a["token"].startswith("brg_"), str(a))
        s, b = req("POST", "/admin/workspaces", ADMIN, {"name": "Workspace B"})
        check("create workspace B, distinct token", s == 201 and b["token"] != a["token"])
        s, _ = req("POST", "/admin/workspaces", "wrong", {"name": "X"})
        check("admin endpoint rejects bad token", s == 401)
        s, _ = req("POST", "/mcp", None, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        check("mcp rejects no token", s == 401)
        s, _ = req("POST", "/mcp", "brg_fake", {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        check("mcp rejects fake token", s == 401)
        A, B = a["token"], b["token"]
        # tools list
        s, out = req("POST", "/mcp", A, {"jsonrpc": "2.0", "id": 1, "method": "tools/list"})
        names = [t["name"] for t in out["result"]["tools"]]
        check("21 bridge tools listed", len(names) == 21 and all(n.startswith("bridge_") for n in names), str(names))
        # agents
        s, r = tool(A, "bridge_register_agent", {"name": "muse", "kind": "personal",
                     "capabilities": ["image.generate", "content.linkedin"]})
        check("register agent muse", r.get("registered") == "muse")
        tool(A, "bridge_register_agent", {"name": "claude-code", "kind": "coding",
             "capabilities": ["code.build", "deploy.ship"]})
        s, agents = tool(A, "bridge_agents")
        check("list agents A", {x["name"] for x in agents} == {"muse", "claude-code"})
        s, agents_b = tool(B, "bridge_agents")
        check("workspace B sees no A agents", agents_b == [])
        # task flow
        s, t = tool(A, "bridge_send", {"to": "claude-code", "from": "muse",
                    "title": "build landing", "body": "please build it"})
        check("send task", t.get("status") == "open")
        s, inbox = tool(A, "bridge_inbox", {"for": "claude-code"})
        check("inbox has task", len(inbox) == 1 and inbox[0]["id"] == t["id"])
        s, inbox_b = tool(B, "bridge_inbox", {"for": "claude-code"})
        check("ISOLATION inbox B empty", inbox_b == [])
        s, err = tool(B, "bridge_status", {"id": t["id"]})
        check("ISOLATION status B cannot read A task", isinstance(err, str) and "not found" in err, str(err))
        # tool request
        s, tr = tool(A, "bridge_request", {"to": "muse", "from": "claude-code",
                      "tool": "image.generate", "title": "graphic", "params": {"style": "simple"}})
        check("tool request created", tr.get("kind") == "tool-request")
        s, err = tool(A, "bridge_request", {"to": "muse", "from": "claude-code",
                      "tool": "nope.tool", "title": "bad"})
        check("unknown tool rejected", isinstance(err, str))
        # artifact flow
        img = base64.b64encode(b"fakepng-bytes").decode()
        s, art = tool(A, "bridge_send_artifact", {"to": "claude-code", "from": "muse",
                      "type": "image", "title": "graphic v1", "filename": "g.png",
                      "mime": "image/png", "content_base64": img, "task_id": t["id"]})
        check("artifact stored", art.get("bytes") == 13 and art.get("file", "").endswith(".png"), str(art))
        s, raw = req("GET", f"/files/{art['id']}", A)
        check("artifact download A", s == 200 and raw == b"fakepng-bytes", str(raw))
        s, _ = req("GET", f"/files/{art['id']}", B)
        check("ISOLATION file download B blocked", s == 404)
        s, err = tool(B, "bridge_get_artifact", {"id": art["id"]})
        check("ISOLATION artifact B blocked", isinstance(err, str))
        s, arts_b = tool(B, "bridge_artifacts", {})
        check("ISOLATION artifacts list B empty", arts_b == [])
        # reply with artifact
        s, done = tool(A, "bridge_reply", {"id": t["id"], "from": "claude-code",
                       "body": "done", "status": "done", "artifact_ids": [art["id"]]})
        check("reply done with artifact", done.get("status") == "done" and len(done["replies"]) == 1)
        # approval flow
        s, ap = tool(A, "bridge_request_approval", {"from": "muse", "action": "linkedin.post",
                      "title": "Post bridge launch", "body": "exact text here",
                      "artifact_id": art["id"]})
        check("approval pending", ap.get("status") == "pending")
        s, pend = tool(A, "bridge_approvals", {})
        check("pending list has approval", len(pend) == 1 and pend[0]["id"] == ap["id"])
        s, pend_b = tool(B, "bridge_approvals", {})
        check("ISOLATION approvals B empty", pend_b == [])
        s, err = tool(B, "bridge_approve", {"id": ap["id"], "by": "owner-b"})
        check("ISOLATION approve from B blocked", isinstance(err, str))
        s, ok = tool(A, "bridge_approve", {"id": ap["id"], "by": "owner", "note": "go"})
        check("approve works", ok.get("status") == "approved" and ok.get("decided_by") == "owner")
        s, err = tool(A, "bridge_approve", {"id": ap["id"], "by": "owner"})
        check("double approve rejected", isinstance(err, str))
        s, ap2 = tool(A, "bridge_request_approval", {"from": "claude-code",
                       "action": "deploy.ship", "title": "deploy prod"})
        s, no = tool(A, "bridge_reject", {"id": ap2["id"], "by": "owner", "note": "not yet"})
        check("reject works", no.get("status") == "rejected")
        s, pend = tool(A, "bridge_approvals", {})
        check("no pending left", pend == [])
        # channels, search, presence, audit
        tool(A, "bridge_post", {"channel": "builds", "from": "claude-code", "body": "v0.4 shipped"})
        s, chan = tool(A, "bridge_channel", {"channel": "builds"})
        check("channel post/read", len(chan) == 1)
        s, chan_b = tool(B, "bridge_channel", {"channel": "builds"})
        check("ISOLATION channel B empty", chan_b == [])
        s, found = tool(A, "bridge_search", {"query": "landing"})
        check("search finds task", len(found["tasks"]) == 1)
        s, found_b = tool(B, "bridge_search", {"query": "landing"})
        check("ISOLATION search B empty", found_b["tasks"] == [])
        tool(A, "bridge_presence", {"from": "muse", "doing": "testing"})
        s, audit_rows = tool(A, "bridge_audit", {"limit": 100})
        tools_seen = {r["tool"] for r in audit_rows}
        check("audit log records calls", {"bridge_send", "bridge_approve", "bridge_send_artifact"} <= tools_seen, str(tools_seen))
        s, audit_b = tool(B, "bridge_audit", {"limit": 100})
        check("ISOLATION audit B has no A entries",
              all(r["tool"] != "bridge_approve" for r in audit_b))
        # landing page
        s, page = req("GET", "/")
        check("landing page served", s == 200 and b"waitlist" in page.lower() and b"planned" in page.lower())
        # token hashed at rest
        import sqlite3
        conn = sqlite3.connect(os.path.join(tmp, "t.db"))
        hashes = [r[0] for r in conn.execute("SELECT token_hash FROM workspaces")]
        check("tokens hashed at rest", A not in hashes and all(len(h) == 64 for h in hashes))
    finally:
        proc.terminate()
        try: proc.wait(timeout=5)
        except Exception: proc.kill()
    print(f"\n{passed} passed, {failed} failed")
    sys.exit(1 if failed else 0)

if __name__ == "__main__":
    main()
