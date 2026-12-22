#!/usr/bin/env python3
"""muse-claude-code-mcp-bridge, hosted version v0.4.0. Stdlib only, SQLite.

WORK IN PROGRESS, not production ready, do not deploy. The approval gates and
the audit log described here have known flaws: see README-HOSTED.md.

Multi-workspace: each workspace gets its own bearer token (only its
SHA-256 hash is stored). Every row carries workspace_id and every query
is scoped by it, so token A cannot read workspace B.

Agents register with name + capabilities. Approval gates: an agent
requests approval for a risky action (post, send, spend, deploy);
the owner approves/rejects; nothing here executes the action itself.
Audit log records every tool call. Basic per-token rate limit.

MCP interface: POST /mcp JSON-RPC (initialize, tools/list, tools/call),
same bridge_* tool names as the single-user server, plus:
  bridge_register_agent, bridge_agents,
  bridge_request_approval, bridge_approvals, bridge_approve,
  bridge_reject, bridge_audit

Run:  BRIDGE_ADMIN_TOKEN=secret python3 server.py        (PORT env)
Make a workspace (token shown once):
  python3 server.py create-workspace "My workspace"
  or POST /admin/workspaces {"name": "..."} with admin bearer token.
"""
import base64, datetime, hashlib, json, os, secrets, sqlite3, sys, time, uuid
from collections import defaultdict, deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("BRIDGE_DB", os.path.join(BASE, "bridge.db"))
FILES = os.environ.get("BRIDGE_FILES", os.path.join(BASE, "files"))
ADMIN_TOKEN = os.environ.get("BRIDGE_ADMIN_TOKEN", "")
MAX_B64 = 8 * 1024 * 1024
RATE_LIMIT = int(os.environ.get("BRIDGE_RATE_LIMIT", "120"))  # per token per minute
ARTIFACT_TYPES = ["image", "video", "audio", "file", "blog", "linkedin",
                  "social", "build", "text", "link", "report"]
CHANNELS = ["general", "builds", "content", "alerts"]

# Starter catalogs; registered agents can declare any capability ids.
CATALOGS = {
 "muse": [
  {"id": "image.generate", "what": "Generate or edit images/graphics", "approval": "none"},
  {"id": "video.generate", "what": "Generate/edit short video", "approval": "none"},
  {"id": "audio.voice", "what": "Voice notes and narration", "approval": "none"},
  {"id": "research.web", "what": "Web research with sources", "approval": "none"},
  {"id": "content.linkedin", "what": "Draft LinkedIn posts", "approval": "owner to post"},
  {"id": "content.blog", "what": "Draft blog posts and docs", "approval": "owner to publish"},
  {"id": "email.read", "what": "Search/read email", "approval": "none"},
  {"id": "email.send", "what": "Send email", "approval": "owner"},
  {"id": "calendar.read", "what": "Read calendar", "approval": "none"},
  {"id": "calendar.book", "what": "Book calendar events", "approval": "owner"},
  {"id": "shopping.find", "what": "Find/compare products", "approval": "none"},
  {"id": "shopping.buy", "what": "Buy/book things", "approval": "owner"},
  {"id": "files.make", "what": "Documents, decks, spreadsheets, web pages", "approval": "none"},
  {"id": "schedule.cron", "what": "Recurring checks and reminders", "approval": "owner"},
  {"id": "browser.act", "what": "Act on websites in a browser", "approval": "owner for commits"},
 ],
 "claude-code": [
  {"id": "code.build", "what": "Write/edit code", "approval": "none"},
  {"id": "code.test", "what": "Run tests and builds", "approval": "none"},
  {"id": "deploy.ship", "what": "Deploy and push", "approval": "owner for production"},
  {"id": "video.render", "what": "Render/edit video locally", "approval": "none"},
  {"id": "files.local", "what": "Local files and repos", "approval": "none"},
 ],
}

def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def nid(): return uuid.uuid4().hex[:12]
def token_hash(t): return hashlib.sha256(t.encode()).hexdigest()

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn

SCHEMA = """
CREATE TABLE IF NOT EXISTS workspaces(
  id TEXT PRIMARY KEY, name TEXT, token_hash TEXT UNIQUE, created TEXT);
CREATE TABLE IF NOT EXISTS agents(
  workspace_id TEXT, name TEXT, kind TEXT, capabilities TEXT, registered TEXT,
  PRIMARY KEY(workspace_id, name));
CREATE TABLE IF NOT EXISTS tasks(
  id TEXT PRIMARY KEY, workspace_id TEXT, sender TEXT, recipient TEXT,
  title TEXT, body TEXT, kind TEXT, tool TEXT, params TEXT,
  priority TEXT, status TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS replies(
  id TEXT PRIMARY KEY, workspace_id TEXT, task_id TEXT, sender TEXT,
  body TEXT, artifact_ids TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS artifacts(
  id TEXT PRIMARY KEY, workspace_id TEXT, sender TEXT, recipient TEXT,
  type TEXT, title TEXT, body TEXT, url TEXT, filename TEXT, mime TEXT,
  file TEXT, bytes INTEGER, task_id TEXT, meta TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS posts(
  id TEXT PRIMARY KEY, workspace_id TEXT, channel TEXT, sender TEXT,
  body TEXT, created TEXT);
CREATE TABLE IF NOT EXISTS approvals(
  id TEXT PRIMARY KEY, workspace_id TEXT, requested_by TEXT, action TEXT,
  title TEXT, body TEXT, task_id TEXT, artifact_id TEXT,
  status TEXT, decided_by TEXT, decision_note TEXT, created TEXT, decided TEXT);
CREATE TABLE IF NOT EXISTS presence(
  workspace_id TEXT, agent TEXT, doing TEXT, updated TEXT,
  PRIMARY KEY(workspace_id, agent));
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY AUTOINCREMENT, workspace_id TEXT, actor TEXT,
  tool TEXT, detail TEXT, created TEXT);
"""
def init_db():
    conn = db(); conn.executescript(SCHEMA); conn.commit(); conn.close()

def create_workspace(name):
    init_db()
    ws_id, token = nid(), "brg_" + secrets.token_urlsafe(32)
    conn = db()
    conn.execute("INSERT INTO workspaces VALUES (?,?,?,?)",
                 (ws_id, name, token_hash(token), now()))
    conn.commit(); conn.close()
    return {"workspace_id": ws_id, "name": name, "token": token,
            "note": "shown once, store it in a password manager"}

def workspace_for_token(token):
    if not token: return None
    conn = db()
    row = conn.execute("SELECT id, name FROM workspaces WHERE token_hash=?",
                       (token_hash(token),)).fetchone()
    conn.close()
    return dict(row) if row else None

def audit(conn, ws, actor, tool, detail=""):
    conn.execute("INSERT INTO audit(workspace_id,actor,tool,detail,created) VALUES (?,?,?,?,?)",
                 (ws, actor, tool, str(detail)[:500], now()))

def rowdict(r): return dict(r) if r else None

TOOLS = [
 {"name": "bridge_capabilities", "description": "Artifact types, channels, limits, approval rule.",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "bridge_register_agent", "description": "Register an agent in this workspace with its capability ids, e.g. muse, claude-code, cursor, codex.",
  "inputSchema": {"type": "object", "properties": {
    "name": {"type": "string"}, "kind": {"type": "string"},
    "capabilities": {"type": "array", "items": {"type": "string"}}},
   "required": ["name"]}},
 {"name": "bridge_agents", "description": "List registered agents and capabilities in this workspace.",
  "inputSchema": {"type": "object", "properties": {}}},
 {"name": "bridge_tool_catalog", "description": "Starter tool catalogs (muse, claude-code) plus capabilities registered agents declared.",
  "inputSchema": {"type": "object", "properties": {
    "side": {"type": "string", "enum": ["muse", "claude-code", "both"]}}}},
 {"name": "bridge_request", "description": "Request another agent run a catalog/declared tool. Creates a tool-request task; owner-approval tools need bridge_request_approval first.",
  "inputSchema": {"type": "object", "properties": {
    "to": {"type": "string"}, "from": {"type": "string"}, "tool": {"type": "string"},
    "title": {"type": "string"}, "params": {"type": "object"}, "body": {"type": "string"}},
   "required": ["to", "from", "tool", "title"]}},
 {"name": "bridge_send", "description": "Send a task/message to another agent in this workspace.",
  "inputSchema": {"type": "object", "properties": {
    "to": {"type": "string"}, "from": {"type": "string"}, "title": {"type": "string"},
    "body": {"type": "string"},
    "kind": {"type": "string", "enum": ["task", "question", "update", "build", "content"]},
    "priority": {"type": "string", "enum": ["low", "normal", "high"]}},
   "required": ["to", "from", "title", "body"]}},
 {"name": "bridge_inbox", "description": "Open tasks addressed to you.",
  "inputSchema": {"type": "object", "properties": {"for": {"type": "string"}}, "required": ["for"]}},
 {"name": "bridge_reply", "description": "Reply to a task, set status done/blocked/open, attach artifact ids.",
  "inputSchema": {"type": "object", "properties": {
    "id": {"type": "string"}, "from": {"type": "string"}, "body": {"type": "string"},
    "status": {"type": "string", "enum": ["done", "blocked", "open"]},
    "artifact_ids": {"type": "array", "items": {"type": "string"}}},
   "required": ["id", "from", "body", "status"]}},
 {"name": "bridge_status", "description": "One task with replies.",
  "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
 {"name": "bridge_send_artifact", "description": "Send image/video/audio/file/blog/linkedin/social/build/text/link/report artifact. Base64 up to 8MB or URL for large media. Drafts never auto-post.",
  "inputSchema": {"type": "object", "properties": {
    "to": {"type": "string"}, "from": {"type": "string"},
    "type": {"type": "string", "enum": ARTIFACT_TYPES}, "title": {"type": "string"},
    "body": {"type": "string"}, "url": {"type": "string"}, "filename": {"type": "string"},
    "mime": {"type": "string"}, "content_base64": {"type": "string"},
    "task_id": {"type": "string"}, "meta": {"type": "object"}},
   "required": ["to", "from", "type", "title"]}},
 {"name": "bridge_artifacts", "description": "List artifacts newest first, filter type/recipient.",
  "inputSchema": {"type": "object", "properties": {
    "type": {"type": "string", "enum": ARTIFACT_TYPES}, "for": {"type": "string"},
    "limit": {"type": "integer"}}}},
 {"name": "bridge_get_artifact", "description": "One artifact; download file via GET /files/<id> with workspace token.",
  "inputSchema": {"type": "object", "properties": {"id": {"type": "string"}}, "required": ["id"]}},
 {"name": "bridge_post", "description": "Post to channel general/builds/content/alerts.",
  "inputSchema": {"type": "object", "properties": {
    "channel": {"type": "string", "enum": CHANNELS}, "from": {"type": "string"},
    "body": {"type": "string"}}, "required": ["channel", "from", "body"]}},
 {"name": "bridge_channel", "description": "Read recent channel posts.",
  "inputSchema": {"type": "object", "properties": {
    "channel": {"type": "string", "enum": CHANNELS}, "limit": {"type": "integer"}},
   "required": ["channel"]}},
 {"name": "bridge_search", "description": "Search this workspace's tasks, artifacts, posts.",
  "inputSchema": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}},
 {"name": "bridge_presence", "description": "Heartbeat: report online/doing, returns workspace presence.",
  "inputSchema": {"type": "object", "properties": {
    "from": {"type": "string"}, "doing": {"type": "string"}}, "required": ["from"]}},
 {"name": "bridge_request_approval", "description": "Ask the owner to approve a risky action (post, send, spend, deploy, delete). Returns approval id, status pending. Do not act until approved.",
  "inputSchema": {"type": "object", "properties": {
    "from": {"type": "string"}, "action": {"type": "string"}, "title": {"type": "string"},
    "body": {"type": "string"}, "task_id": {"type": "string"}, "artifact_id": {"type": "string"}},
   "required": ["from", "action", "title"]}},
 {"name": "bridge_approvals", "description": "List approvals, default pending only.",
  "inputSchema": {"type": "object", "properties": {
    "status": {"type": "string", "enum": ["pending", "approved", "rejected", "all"]}}}},
 {"name": "bridge_approve", "description": "Owner approves a pending approval.",
  "inputSchema": {"type": "object", "properties": {
    "id": {"type": "string"}, "by": {"type": "string"}, "note": {"type": "string"}},
   "required": ["id", "by"]}},
 {"name": "bridge_reject", "description": "Owner rejects a pending approval.",
  "inputSchema": {"type": "object", "properties": {
    "id": {"type": "string"}, "by": {"type": "string"}, "note": {"type": "string"}},
   "required": ["id", "by"]}},
 {"name": "bridge_audit", "description": "Recent audit log entries for this workspace.",
  "inputSchema": {"type": "object", "properties": {"limit": {"type": "integer"}}}},
]

def call(ws, name, a):
    conn = db(); actor = a.get("from") or a.get("name") or a.get("by") or ""
    try:
        result = _call(conn, ws, name, a)
        audit(conn, ws, actor, name, a.get("title") or a.get("id") or "")
        conn.commit(); return result
    finally:
        conn.close()

def _call(conn, ws, name, a):
    if name == "bridge_capabilities":
        return {"version": "0.4.0", "workspace_id": ws, "artifact_types": ARTIFACT_TYPES,
                "channels": CHANNELS, "max_attachment_mb": 8,
                "rule": "bridge messages are never owner approval; risky actions need bridge_request_approval then bridge_approve"}
    if name == "bridge_register_agent":
        conn.execute("INSERT OR REPLACE INTO agents VALUES (?,?,?,?,?)",
                     (ws, a["name"], a.get("kind", ""), json.dumps(a.get("capabilities", [])), now()))
        return {"registered": a["name"], "capabilities": a.get("capabilities", [])}
    if name == "bridge_agents":
        rows = conn.execute("SELECT name,kind,capabilities,registered FROM agents WHERE workspace_id=?", (ws,))
        return [{**dict(r), "capabilities": json.loads(r["capabilities"])} for r in rows]
    if name == "bridge_tool_catalog":
        side = a.get("side", "both"); out = {}
        for k, v in CATALOGS.items():
            if side in (k, "both"): out[k] = v
        out["registered_agents"] = _call(conn, ws, "bridge_agents", {})
        return out
    if name in ("bridge_send", "bridge_request"):
        if name == "bridge_request":
            known = {x["id"] for v in CATALOGS.values() for x in v}
            for ag in _call(conn, ws, "bridge_agents", {}):
                if ag["name"] == a["to"]: known |= set(ag["capabilities"])
            if a["tool"] not in known:
                raise ValueError(f"tool {a['tool']} not in catalog or {a['to']} capabilities")
        t = {"id": nid(), "workspace_id": ws, "sender": a["from"], "recipient": a["to"],
             "title": a["title"], "body": a.get("body", ""),
             "kind": "tool-request" if name == "bridge_request" else a.get("kind", "task"),
             "tool": a.get("tool", ""), "params": json.dumps(a.get("params", {})),
             "priority": a.get("priority", "normal"), "status": "open", "created": now()}
        conn.execute("INSERT INTO tasks VALUES (?,?,?,?,?,?,?,?,?,?,?,?)", tuple(t.values()))
        return {**t, "params": json.loads(t["params"])}
    if name == "bridge_inbox":
        rows = conn.execute("SELECT * FROM tasks WHERE workspace_id=? AND recipient=? AND status='open' ORDER BY created",
                            (ws, a["for"]))
        return [dict(r) for r in rows]
    if name == "bridge_status":
        t = conn.execute("SELECT * FROM tasks WHERE workspace_id=? AND id=?", (ws, a["id"])).fetchone()
        if not t: raise ValueError("task not found in this workspace")
        reps = conn.execute("SELECT * FROM replies WHERE workspace_id=? AND task_id=? ORDER BY created",
                            (ws, a["id"]))
        return {**dict(t), "replies": [dict(r) for r in reps]}
    if name == "bridge_reply":
        _call(conn, ws, "bridge_status", {"id": a["id"]})  # isolation check
        conn.execute("INSERT INTO replies VALUES (?,?,?,?,?,?,?)",
                     (nid(), ws, a["id"], a["from"], a["body"],
                      json.dumps(a.get("artifact_ids", [])), now()))
        conn.execute("UPDATE tasks SET status=? WHERE workspace_id=? AND id=?",
                     (a["status"], ws, a["id"]))
        return _call(conn, ws, "bridge_status", {"id": a["id"]})
    if name == "bridge_send_artifact":
        art = {"id": nid(), "workspace_id": ws, "sender": a["from"], "recipient": a["to"],
               "type": a["type"], "title": a["title"], "body": a.get("body", ""),
               "url": a.get("url", ""), "filename": a.get("filename", ""),
               "mime": a.get("mime", ""), "file": "", "bytes": 0,
               "task_id": a.get("task_id", ""), "meta": json.dumps(a.get("meta", {})),
               "created": now()}
        if a.get("content_base64"):
            raw = base64.b64decode(a["content_base64"])
            if len(raw) > MAX_B64: raise ValueError("attachment over 8MB, send url instead")
            folder = os.path.join(FILES, ws); os.makedirs(folder, exist_ok=True)
            ext = os.path.splitext(art["filename"])[1][:10]
            art["file"] = art["id"] + ext; art["bytes"] = len(raw)
            with open(os.path.join(folder, art["file"]), "wb") as f: f.write(raw)
        conn.execute("INSERT INTO artifacts VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", tuple(art.values()))
        return art
    if name == "bridge_artifacts":
        q = "SELECT * FROM artifacts WHERE workspace_id=?"; args = [ws]
        if a.get("type"): q += " AND type=?"; args.append(a["type"])
        if a.get("for"): q += " AND recipient IN (?, 'both')"; args.append(a["for"])
        q += " ORDER BY created DESC LIMIT ?"; args.append(int(a.get("limit", 20)))
        return [dict(r) for r in conn.execute(q, args)]
    if name == "bridge_get_artifact":
        r = conn.execute("SELECT * FROM artifacts WHERE workspace_id=? AND id=?",
                         (ws, a["id"])).fetchone()
        if not r: raise ValueError("artifact not found in this workspace")
        return dict(r)
    if name == "bridge_post":
        p = {"id": nid(), "workspace_id": ws, "channel": a["channel"],
             "sender": a["from"], "body": a["body"], "created": now()}
        conn.execute("INSERT INTO posts VALUES (?,?,?,?,?,?)", tuple(p.values())); return p
    if name == "bridge_channel":
        rows = conn.execute("SELECT * FROM posts WHERE workspace_id=? AND channel=? ORDER BY created DESC LIMIT ?",
                            (ws, a["channel"], int(a.get("limit", 20))))
        return [dict(r) for r in reversed(list(rows))]
    if name == "bridge_search":
        like = f"%{a['query']}%"
        grab = lambda sql: [dict(r) for r in conn.execute(sql, (ws, like, like))]
        return {
          "tasks": grab("SELECT * FROM tasks WHERE workspace_id=? AND (title LIKE ? OR body LIKE ?)"),
          "artifacts": grab("SELECT * FROM artifacts WHERE workspace_id=? AND (title LIKE ? OR body LIKE ?)"),
          "posts": grab("SELECT * FROM posts WHERE workspace_id=? AND (body LIKE ? OR channel LIKE ?)") }
    if name == "bridge_presence":
        conn.execute("INSERT OR REPLACE INTO presence VALUES (?,?,?,?)",
                     (ws, a["from"], a.get("doing", ""), now()))
        return [dict(r) for r in conn.execute(
            "SELECT agent,doing,updated FROM presence WHERE workspace_id=?", (ws,))]
    if name == "bridge_request_approval":
        ap = {"id": nid(), "workspace_id": ws, "requested_by": a["from"],
              "action": a["action"], "title": a["title"], "body": a.get("body", ""),
              "task_id": a.get("task_id", ""), "artifact_id": a.get("artifact_id", ""),
              "status": "pending", "decided_by": "", "decision_note": "",
              "created": now(), "decided": ""}
        conn.execute("INSERT INTO approvals VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)", tuple(ap.values()))
        return ap
    if name == "bridge_approvals":
        status = a.get("status", "pending")
        if status == "all":
            rows = conn.execute("SELECT * FROM approvals WHERE workspace_id=? ORDER BY created DESC", (ws,))
        else:
            rows = conn.execute("SELECT * FROM approvals WHERE workspace_id=? AND status=? ORDER BY created DESC",
                                (ws, status))
        return [dict(r) for r in rows]
    if name in ("bridge_approve", "bridge_reject"):
        status = "approved" if name == "bridge_approve" else "rejected"
        cur = conn.execute(
            "UPDATE approvals SET status=?, decided_by=?, decision_note=?, decided=? "
            "WHERE workspace_id=? AND id=? AND status='pending'",
            (status, a["by"], a.get("note", ""), now(), ws, a["id"]))
        if cur.rowcount == 0:
            raise ValueError("approval not found, not pending, or not in this workspace")
        return dict(conn.execute("SELECT * FROM approvals WHERE workspace_id=? AND id=?",
                                 (ws, a["id"])).fetchone())
    if name == "bridge_audit":
        rows = conn.execute("SELECT actor,tool,detail,created FROM audit WHERE workspace_id=? ORDER BY id DESC LIMIT ?",
                            (ws, int(a.get("limit", 50))))
        return [dict(r) for r in rows]
    raise ValueError("unknown tool")

_hits = defaultdict(deque)
def rate_ok(key):
    q, t = _hits[key], time.time()
    while q and q[0] < t - 60: q.popleft()
    if len(q) >= RATE_LIMIT: return False
    q.append(t); return True

class H(BaseHTTPRequestHandler):
    def log_message(self, *x): pass
    def _bearer(self):
        h = self.headers.get("Authorization", "")
        return h[7:] if h.startswith("Bearer ") else ""
    def _workspace(self): return workspace_for_token(self._bearer())
    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"
        if self.path == "/admin/workspaces":
            if not ADMIN_TOKEN or self._bearer() != ADMIN_TOKEN:
                return self._send(401, {"error": "admin token required"})
            try: name = json.loads(raw).get("name", "workspace")
            except Exception: return self._send(400, {"error": "bad json"})
            return self._send(201, create_workspace(name))
        ws = self._workspace()
        if not ws: return self._send(401, {"error": "unauthorised: workspace token required"})
        if not rate_ok(token_hash(self._bearer())):
            return self._send(429, {"error": "rate limit, retry in a minute"})
        try: req = json.loads(raw)
        except Exception: return self._send(400, {"error": "bad json"})
        method, rid, p = req.get("method"), req.get("id"), req.get("params") or {}
        try:
            if method == "initialize":
                result = {"protocolVersion": "2025-03-26", "capabilities": {"tools": {}},
                          "serverInfo": {"name": "muse-claude-code-mcp-bridge-hosted", "version": "0.4.0"}}
            elif method == "notifications/initialized":
                return self._send(202, None)
            elif method == "tools/list":
                result = {"tools": TOOLS}
            elif method == "tools/call":
                out = call(ws["id"], p["name"], p.get("arguments") or {})
                result = {"content": [{"type": "text", "text": json.dumps(out, indent=2)}]}
            elif method == "ping":
                result = {}
            else:
                return self._send(200, {"jsonrpc": "2.0", "id": rid,
                    "error": {"code": -32601, "message": f"method not found: {method}"}})
        except Exception as e:
            return self._send(200, {"jsonrpc": "2.0", "id": rid,
                "error": {"code": -32000, "message": str(e)}})
        self._send(200, {"jsonrpc": "2.0", "id": rid, "result": result})
    def do_GET(self):
        if self.path.startswith("/files/"):
            ws = self._workspace()
            if not ws: return self._send(401, {"error": "unauthorised"})
            art_id = os.path.splitext(os.path.basename(self.path[7:]))[0]
            conn = db()
            r = conn.execute("SELECT file FROM artifacts WHERE workspace_id=? AND id=?",
                             (ws["id"], art_id)).fetchone(); conn.close()
            if not r or not r["file"]: return self._send(404, {"error": "not found in this workspace"})
            path = os.path.join(FILES, ws["id"], r["file"])
            if not os.path.isfile(path): return self._send(404, {"error": "file missing"})
            with open(path, "rb") as f: body = f.read()
            self.send_response(200); self.send_header("Content-Length", str(len(body)))
            self.end_headers(); self.wfile.write(body); return
        if self.path in ("/", "/index.html"):
            page = os.path.join(BASE, "index.html")
            if os.path.isfile(page):
                with open(page, "rb") as f: body = f.read()
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body))); self.end_headers()
                self.wfile.write(body); return
        self._send(200, {"ok": True, "service": "muse-claude-code-mcp-bridge-hosted", "version": "0.4.0",
                         "tools": [t["name"] for t in TOOLS]})
    def _send(self, code, obj):
        body = b"" if obj is None else json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)

if __name__ == "__main__":
    init_db()
    if len(sys.argv) > 2 and sys.argv[1] == "create-workspace":
        print(json.dumps(create_workspace(" ".join(sys.argv[2:])), indent=2)); sys.exit(0)
    port = int(os.environ.get("PORT", "8765"))
    print(f"bridge-hosted v0.4.0 on :{port}, db={DB_PATH}, "
          f"admin={'on' if ADMIN_TOKEN else 'OFF (set BRIDGE_ADMIN_TOKEN)'}")
    ThreadingHTTPServer(("0.0.0.0", port), H).serve_forever()
