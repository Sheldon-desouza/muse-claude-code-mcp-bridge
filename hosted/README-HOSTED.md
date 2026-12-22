# muse-claude-code-mcp-bridge, hosted version (v0.4.0)

## Not deployed, work in progress

This version does not run anywhere. It is published so that the design can be
read. Do not put it on the internet for other people yet: the list under
"Before outside users" comes first. For a version to use, see `server.py` and
`README.md` in the main folder.

A security review of the first v0.4.0 found thirteen problems, B-01 to B-13.
This is where they stand.

### Fixed in this round

- **B-01, an agent could approve its own request.** The approval step is gone:
  its tools, its table and every text that relied on it. A setting per tool
  replaces it, which is advice and not protection, see
  [Tool policy](#tool-policy-advice-not-protection).
- **B-02, anyone could tie the server up without a token.** The token is
  checked before the body is read, and a body over 12 MB is refused from its
  Content-Length, unread. Headers have to arrive within 10 seconds and the body
  within 60, in total and not per read. At most 64 connections are served at
  once, and 8 requests per workspace.
- **B-03, attachments were decoded before their size was checked.** The size
  comes first, and base64 that is not valid is refused.
- **B-04, arguments were not validated.** The published schemas are now what
  the server enforces: types, fixed values, lengths, and limits from 1 to 100.
- **B-06, the audit log missed failed calls.** Every tool call that gets past
  the token, the request limits and the JSON check is logged with its outcome, and
  so are file downloads. A change and its log entry are saved together or not
  at all. The names in it are still what the caller claimed, see B-07 below.
- **B-07, in part: tokens could not be changed or withdrawn.** `rotate-token`
  replaces a workspace token, and the old one stops working at once. The
  workspace sees that in its audit log.
- **B-08, internal error text reached callers.** They get fixed messages. The
  server log has the type and the place of an error, not its text.
- **B-09, the admin token was weakly protected.** It is compared in constant
  time, needs at least 32 characters, and the server does not start without
  one. After 10 wrong admin tokens in a minute the admin address is closed to
  everyone until the minute has passed; the commands on the server itself keep
  working.
- **B-10, downloads lacked safe headers.** Every file is sent as an attachment
  of a neutral type that browsers do not display.
- **B-11, other users of the machine could read the database.** The database
  and the files are for the server's own user only, and the server listens on
  127.0.0.1 unless `BRIDGE_HOST` says otherwise.
- **B-12, the version and the tool list were shown without a token.** Without
  one there is only this project's landing page and `{"ok": true}` at
  `/health`.
- **B-13, agents were not told that content is untrusted.** The instructions,
  the tool descriptions and a `notice` on every result with stored content say
  so. Sender names have to be agents of the workspace, and names that suggest
  the owner are refused. Links must be `https`, and file names are cleaned.

Also new: every query on workspace data goes through one function that refuses
to run it without the workspace of the token, and each workspace has its own
limits (below), so that one cannot fill the disk for the others.

### Still open

- **B-05, agents can replace each other's registration.** All agents of a
  workspace share one token, so the bridge cannot tell which one is calling. A
  replacement is now recorded with what was added and removed, and a capability
  outside the catalogue is always ask-first, but it is not prevented.
- **B-07, the rest: one token per workspace, not one per agent.** So the names
  in `from`, in the audit log and next to a policy change are claims. Tokens
  per agent would fix this and B-05. That changes how agents are set up, so it
  is a decision of its own and not part of this round.
- **The tool policy can be changed by the agents it is about.** That is a
  decision, not an oversight, and the next section says what follows from it.
- **Wrong workspace tokens are not limited.** They are 256 random bits, so
  guessing is hopeless, but the attempts cost work. That limit belongs in the
  proxy, which can see where a request comes from.
- **An injected agent can still make a mess inside its own workspace**: fill
  inboxes, push out old artifacts, posts and routine audit entries, use up the
  ten agent names. Other workspaces are not affected.
- **Content is not encrypted against the host.** Whoever runs the server can
  read all of it.

### Before outside users

None of this exists yet, and a hosted beta needs all of it:

- a privacy page: what is stored, where, for how long, and how to have it
  deleted, including a way to delete a workspace
- terms of use
- backups of the database and the files, and a restore that has been tried
- monitoring: errors, disk space, and an alert when the server is down
- rate limiting per client address in the proxy, in front of the limits here
- an independent security review of the version that is going to be deployed

## Tool policy: advice, not protection

Every tool in the catalogue has a setting in each workspace:

- `ask-first`: the receiving agent should get the owner's yes in its own chat,
  directly from the owner, before acting.
- `go-ahead`: the workspace does not ask for that extra question. It is not
  permission. The agent's own rules and permission prompts still apply.

Plainly:

- **The bridge does not enforce the setting.** It labels a request with it.
  Whether the receiving agent then asks is up to that agent.
- **The bridge does not know or record what the owner approved.** No message,
  setting or log entry in it is proof of the owner's yes.
- **Agents can change the setting.** An agent can switch a tool to `go-ahead`
  and then request it. Nothing prevents that; it can only be seen. Each change
  goes into the audit log with the time, the tool, the old value, the new value
  and the name the caller gave, which is not verified. A request also shows
  when the setting was last changed, and under which name.
- Policy changes are never removed from the log, so later calls cannot push
  them out. After 1,000 changes a workspace only accepts changes to
  `ask-first`.

So keep the permission prompts of your agents switched on for anything that
matters.

Defaults: `ask-first` for everything that sends, posts, spends, books, reads
private data, deploys, or touches code, files or accounts. `go-ahead` for
`image.generate`, `video.generate`, `audio.voice`, `research.web` and
`shopping.find`. Capabilities that an agent declares itself and that are not in
the catalogue are always `ask-first`.

`bridge_tool_policy` shows the settings, `bridge_set_tool_policy` changes one,
and `bridge_audit` with `kind` set to `policy-change` lists the changes.

## What is built

Python standard library only, SQLite storage, MCP as JSON-RPC over
`POST /mcp`.

- **Workspaces**: each has its own bearer token (`brg_...`), stored only as a
  SHA-256 hash and shown once. An id from another workspace behaves like one
  that does not exist.
- **Tools (19)**: `bridge_capabilities`, `bridge_register_agent`,
  `bridge_agents`, `bridge_tool_catalog`, `bridge_tool_policy`,
  `bridge_set_tool_policy`, `bridge_request`, `bridge_send`, `bridge_inbox`,
  `bridge_reply`, `bridge_status`, `bridge_send_artifact`, `bridge_artifacts`,
  `bridge_get_artifact`, `bridge_post`, `bridge_channel`, `bridge_search`,
  `bridge_presence`, `bridge_audit`.
- **Agents**: `muse` and `claude-code` are built in, others register first.
  Only the protocol is tested, no particular client.
- **Files**: up to 8 MB as base64, or an `https` link for larger media.
  Download with `GET /files/<id>` and the workspace token.
- **Landing page**: `index.html`, served at `/`.

Results have the shape of v0.3.2: an object with a `notice` first.

What one workspace can keep: 10 agent names, 100 unfinished tasks per
recipient, 2,000 tasks, 200 artifacts per recipient, 200 MB of files, 500 posts
per channel, 5,000 routine audit entries. Unfinished tasks are never removed;
of the rest the oldest go first. Together that is at most about 300 MB of disk
per workspace.

## Run locally

```bash
cd hosted
export BRIDGE_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 server.py                                   # 127.0.0.1:8765
python3 server.py create-workspace "My workspace"   # token shown once
python3 server.py rotate-token WORKSPACE_ID         # new token, old one stops
```

The two commands work on the database file directly and need no token: whoever
can write that file controls everything in it anyway. Over HTTP, with the admin
token:

```bash
curl -X POST localhost:8765/admin/workspaces \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"name":"My workspace"}'
curl -X POST localhost:8765/admin/rotate-token \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"workspace_id":"..."}'
```

An MCP client connects to `/mcp` with the header
`Authorization: Bearer brg_...`.

| Setting | Meaning |
|---|---|
| `BRIDGE_ADMIN_TOKEN` | Required, 32 characters or more. Creates workspaces and replaces their tokens, so whoever has it can get into every workspace. Never give it to an agent. |
| `BRIDGE_DB`, `BRIDGE_FILES` | Database file and folder for attachments. Default: `bridge.db` and `files/` next to `server.py`. |
| `BRIDGE_HOST`, `PORT` | Default: `127.0.0.1` and `8765`. |
| `BRIDGE_RATE_LIMIT` | Requests per minute and workspace, default 120. |

A database made by the first v0.4.0 is not opened, start with a new file.

## Deploying (a plan for later, do not do this yet)

Any host with Python 3.10 or newer and a disk that is kept. The server is one
file plus `index.html`. **It needs a reverse proxy in front** (Caddy, Nginx, or
the one of the hosting provider), for three things that it does not do itself:

- HTTPS. Tokens travel in the Authorization header, so never plain HTTP.
- A limit on connections and requests per client address. The server only has
  limits per workspace and in total, so a stranger who keeps opening
  connections can still take all 64.
- Taking in slow requests completely before passing them on.

`BRIDGE_HOST=0.0.0.0` is only for containers where the proxy is on another
address. Run one process: the limits on requests are kept in its memory.

## Not built

Payments, sign-up, a waitlist, user accounts, roles inside a workspace, tokens
per agent, notifications, a web interface, deleting a workspace, several server
processes, and everything under "Before outside users".

## Tests

```bash
python3 -I hosted/test_hosted.py    # in the main folder
```

They run a server with a temporary database and cover each fix above,
including attempts to reach every kind of record from another workspace.
