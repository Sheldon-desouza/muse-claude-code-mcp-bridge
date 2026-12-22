# muse-claude-code-mcp-bridge, hosted version (v0.4.0)

## Not deployed, work in progress

This version does not run anywhere. It is published so that the design can be
read. Do not put it on the internet for other people yet: the list under
"Before outside users" comes first. For a version to use, see `server.py` and
`README.md` in the main folder.

A security review of the first v0.4.0 found thirteen problems, B-01 to B-13. A
second review, of the fixes, found fifteen more, H-01 to H-15. This is where
they stand.

### Fixed after the first review

- **B-01, an agent could approve its own request.** The approval step is gone:
  its tools, its table and every text that relied on it. A setting per tool
  replaces it, which is advice and not protection, see
  [Tool policy](#tool-policy-advice-not-protection).
- **B-02, anyone could tie the server up without a token.** The token is
  checked before the body is read, and a body over 12 MB is refused from its
  Content-Length, unread. Headers have to arrive within 10 seconds and the body
  within 60, in total and not per read. At most 64 connections are served at
  once, and 8 MCP requests per workspace (key rotation requests are counted
  separately, see the last items under "Still open"). That does not stop strangers from taking
  all 64, see H-04 below.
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
  workspace sees that in its audit log. Since the second review a workspace can
  do this itself, see H-03.
- **B-08, internal error text reached callers.** They get fixed messages. The
  server log has the type and the place of an error, not its text.
- **B-09, the admin token was weakly protected.** It is compared in constant
  time, needs at least 32 characters, and the server does not start without
  one. After 10 wrong admin tokens in a minute further wrong ones get a fixed
  refusal; they never hold up the right one, see H-02.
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

### Fixed after the second review

- **H-01, one workspace could take a whole processor core and about 700 MB.**
  `params` and `meta` may hold 500 values. Results are written without
  indentation, and a long list gives its long texts and objects in full only
  while there is room, about 2.8 MB. The server works on one call per workspace
  at a time, the others of that workspace wait, and a workspace gets 20 seconds
  of processor time per minute. What this does and does not promise
  to other workspaces is under "Still open".
- **H-02, a stranger could keep the operator out.** The admin token is checked
  first, and only wrong ones are counted and refused.
- **H-03, the admin token opened every workspace over the network.** Changing
  a workspace token over HTTP with the admin token is off unless
  `BRIDGE_HTTP_ROTATION=on`; the command on the server stays. A workspace can
  replace its own token with `POST /rotate-token`, up to 10 times a day.
- **H-06, no total limit on uploads in memory.** Request bodies over 64 KB may
  take 96 MB together. After that large ones get a 503, small ones still pass.
- **H-07, names that sound like authority.** More names are refused, also when
  digits or letter pairs stand in for letters (`0wner`, `adrnin`), and so are
  capabilities that read like an approval. The kind of an agent is one of
  `personal`, `coding`, `automation` and `other`. No list can know the owner's
  own name or every misleading one: names stay unverified.
- **H-08, `params` and `meta` could imitate the bridge's own fields.** Keys such
  as `policy`, `policy_note`, `notice`, or anything with `approv` in it, are
  refused there on every level.
- **H-09, registration changes could be pushed out of the audit log.** They are
  now kept like policy changes. After 1,000 of them no more are accepted.
- **H-10, two limits could be used up for good.** The operator can reset them,
  see [Run locally](#run-locally).
- **H-11, a crash during an upload left a file behind.** At its start the server
  deletes files that no record names. So restore the database and the files of
  a backup together: with an older database, newer files are deleted.
- **H-12, a command could create a new database by accident.** Commands refuse
  to run if there is no database, and print the path of the one they use. Only
  `create-workspace` makes one, and only at a path given in `BRIDGE_DB`.
- **H-13, defaults that can cost money.** `image.generate`, `video.generate` and
  `audio.voice` are `ask-first` now.
- **H-14, characters that change the direction of text.** They are removed from
  titles, presence notes and media types, and names cannot have them. Bodies,
  `params` and `meta` keep them, because right-to-left languages use them.
- **H-15, gaps in the audit log.** What a call pushed out of a full store is now
  in its entry: how many, and the first 20 ids. File downloads are logged, but
  without a name, because a download does not give one.

### Still open

- **H-04, strangers without a token can hold all 64 connections.** In the
  review, 90 connections from one address that each sent only a request line
  made a valid client fail 30 times out of 30 over 15 seconds. The server
  cannot prevent this. **A reverse proxy with connection limits per client
  address and full request buffering is REQUIRED before any outside user**, and
  it has to be in place and tested before the server gets a public address.
- **H-05, one shared token per workspace, so every name is a claim** (also B-05
  and the rest of B-07). Any agent can write as any other, change the policy
  under another name, replace a registration, and close another agent's tasks.
  `policy_last_changed_by` and the names in the audit log can name the wrong
  agent. Whoever has the token can also replace it and so lock the others out;
  the operator can undo that with `rotate-token`. Tokens per agent would fix
  this. That changes how agents are set up, so it is a decision of its own.
- **The tool policy can be changed by the agents it is about.** That is a
  decision, not an oversight, and the next section says what follows from it.
- **Wrong workspace tokens are not limited.** They are 256 random bits, so
  guessing is hopeless, but the attempts cost work. That limit belongs in the
  proxy, which can see where a request comes from.
- **An injected agent can still make a mess inside its own workspace**: fill
  inboxes, push out old artifacts, posts and routine audit entries, use up the
  ten agent names and the 1,000 policy and registration changes, and use up the
  requests and the processor time of the minute.
- **Workspaces share one server, so one can still slow the others down.** It
  cannot read or change their data. For speed, the tests show one case: while
  one workspace lists 100 artifacts of 4,900 values each (the case of the
  review, more than the limit of 500 now allows) from eight connections for
  three seconds, every small read of another workspace is answered within a
  second. That is not a promise for every load. Several workspaces together can
  use up the processor, the 64 connections or the memory for uploads, and then
  the others wait or are refused.
- **Content is not encrypted against the host.** Whoever runs the server can
  read all of it.
- **Key rotation requests are outside the per-workspace request limit.** One
  workspace can hold its 8 MCP requests plus up to 20 slow `/rotate-token`
  requests, 28 of the 64 connections. Found in verification, not fixed.
- **Refused requests still cost processor time.** A request refused with 429
  costs about 3 ms and is not counted towards the 20 seconds a minute, so one
  key retrying without pause can keep a processor core busy. The required
  proxy has to rate limit per key or per address. Found in verification, not
  fixed.

### Before outside users

None of this exists yet, and a hosted beta needs all of it:

- a privacy page: what is stored, where, for how long, and how to have it
  deleted, including a way to delete a workspace
- terms of use
- backups of the database and the files, and a restore that has been tried
- monitoring: errors, disk space, and an alert when the server is down
- the reverse proxy that H-04 requires, with limits on connections and requests
  per client address, in place and tested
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
  `ask-first`, until the operator resets the count.

So keep the permission prompts of your agents switched on for anything that
matters.

Defaults: `ask-first` for everything that sends, posts, books, can cost money,
reads private data, deploys, or touches code, files or accounts. That includes
`image.generate`, `video.generate` and `audio.voice`, which can use paid
credits. `go-ahead` only for `research.web` and `shopping.find`. Capabilities that an agent declares itself and that are not in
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
per channel, 5,000 routine audit entries, 1,000 policy changes and 1,000
registration changes. Unfinished tasks addressed to a registered agent name
are never removed; unfinished tasks for a name that is no longer registered
can be removed when space is needed. Of the rest the oldest go first. Together that is at most about 300 MB of disk
per workspace.

## Run locally

```bash
cd hosted
export BRIDGE_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 server.py                                   # 127.0.0.1:8765
python3 server.py create-workspace "My workspace"   # token shown once
python3 server.py rotate-token WORKSPACE_ID         # new token, old one stops
python3 server.py reset-limits WORKSPACE_ID         # see below
```

The commands work on the database file directly and need no token: whoever can
write that file controls everything in it anyway. They need the same `BRIDGE_DB`
as the server, and refuse to run if there is no database.

`reset-limits` is for a workspace that has used up its ten agent names, its
1,000 policy changes or its 1,000 registration changes. It removes all
registrations, so the agents have to register again, and counts both kinds of
change from zero. Policy settings, the audit log and content stay, except that unfinished
tasks for a name that is not registered again can later be removed when space
is needed. The reset is in that log. Look at the log first: normal use does not get there.

Over HTTP, with the admin token:

```bash
curl -X POST localhost:8765/admin/workspaces \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"name":"My workspace"}'
# only if the server was started with BRIDGE_HTTP_ROTATION=on
curl -X POST localhost:8765/admin/rotate-token \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"workspace_id":"..."}'
```

A workspace replaces its own token with the current one. The answer shows the
new token once, and the old one stops at once, so every agent of the workspace
needs the new one. This is not a tool, so that the token does not end up in a
chat and text that an agent reads cannot simply ask for it:

```bash
curl -X POST localhost:8765/rotate-token \
  -H "Authorization: Bearer $WORKSPACE_TOKEN" -d '{}'
```

An MCP client connects to `/mcp` with the header
`Authorization: Bearer brg_...`.

| Setting | Meaning |
|---|---|
| `BRIDGE_ADMIN_TOKEN` | Required, 32 characters or more. Creates workspaces. Never give it to an agent. |
| `BRIDGE_HTTP_ROTATION` | `on` or `off`, default `off`. With `on` the admin token also replaces workspace tokens over HTTP, so whoever has it can get into every workspace whose id they know. |
| `BRIDGE_DB`, `BRIDGE_FILES` | Database file and folder for attachments. Default: `bridge.db` and `files/` next to `server.py`. |
| `BRIDGE_HOST`, `PORT` | Default: `127.0.0.1` and `8765`. |
| `BRIDGE_RATE_LIMIT` | Requests per minute and workspace, default 120. |

A database made by the first v0.4.0 is not opened, start with a new file.

## Deploying (a plan for later, do not do this yet)

Any host with Python 3.10 or newer and a disk that is kept. The server is one
file plus `index.html`. **It needs a reverse proxy in front** (Caddy, Nginx, or
the one of the hosting provider), for three things that it does not do itself.
Without it the server must not be open to anyone outside, see H-04:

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
