# muse-claude-code-mcp-bridge, hosted version (v0.4.0)

## Not deployed, work in progress

This version does not run anywhere. It is published so that the design can be
read. Do not put it on the internet for other people yet: the list under
"Before outside users" comes first. For a version to use, see `server.py` and
`README.md` in the main folder.

A security review of the first v0.4.0 found thirteen problems, B-01 to B-13. A
second review, of the fixes, found fifteen more, H-01 to H-15. This is where
they stand. What was added since then, keys per agent, sign-up, export and
deletion, has tests but has not had a review of its own yet.

### Fixed after the first review

- **B-01, an agent could approve its own request.** The approval step is gone:
  its tools, its table and every text that relied on it. A setting per tool
  replaces it, which is advice and not protection, see
  [Tool policy](#tool-policy-advice-not-protection).
- **B-02, anyone could tie the server up without a token.** The token is
  checked before the body is read, and a body over 12 MB is refused from its
  Content-Length, unread. Headers have to arrive within 10 seconds and the body
  within 60, in total and not per read. At most 64 connections are served at
  once, and per workspace 8 requests of its agents, 4 of its owner and one
  export. That does not stop strangers from taking all 64, see H-04 below.
- **B-03, attachments were decoded before their size was checked.** The size
  comes first, and base64 that is not valid is refused.
- **B-04, arguments were not validated.** The published schemas are now what
  the server enforces: types, fixed values, lengths, and limits from 1 to 100.
- **B-06, the audit log missed failed calls.** Every tool call that gets past
  the token, the request limits and the JSON check is logged with its outcome, and
  so are file downloads. A change and its log entry are saved together or not
  at all. The name in it is that of the agent whose key was used.
- **B-05 and B-07: keys could not be told apart, changed or withdrawn.** Each
  agent has its own key, and the owner can replace or revoke each one, see
  [Keys](#keys). A key that was replaced or revoked stops working at once, also
  for calls that are already under way.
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
  so. Agent names that suggest the owner are refused. Links must be `https`, and
  file names are cleaned.

Every query on workspace data goes through one function that refuses to run it
without the workspace of the key, and each workspace has its own limits (below),
so that one cannot fill the disk for the others.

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
  an owner key over HTTP with the admin token is off unless
  `BRIDGE_HTTP_ROTATION=on`; the command on the server stays. The owner can
  replace the owner key with `POST /rotate-token`, up to 10 times a day.
- **H-05, one shared token per workspace, so every name was a claim.** The name
  of an agent now comes from its key, and a call that gives another name is
  refused and logged. Only the two agents of a task can reply to it or close
  it. See [Keys](#keys) for what a name does and does not say.
- **H-06, no total limit on uploads in memory.** Request bodies over 64 KB may
  take 96 MB together. After that large ones get a 503, small ones still pass.
- **H-07, names that sound like authority.** More names are refused, also when
  digits or letter pairs stand in for letters (`0wner`, `adrnin`), and so are
  capabilities that read like an approval. The kind of an agent is one of
  `personal`, `coding`, `automation` and `other`. Only the owner can add a name.
- **H-08, `params` and `meta` could imitate the bridge's own fields.** Keys such
  as `policy`, `policy_note`, `notice`, or anything with `approv` in it, are
  refused there on every level.
- **H-09, registration changes could be pushed out of the audit log.** They are
  now kept like policy changes. After 1,000 of them no more are accepted.
- **H-10, two limits could be used up for good.** The owner can revoke agents to
  make room for others, and the operator can reset the count of changes, see
  [Run locally](#run-locally).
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
  in its entry: how many, and the first 20 ids. File downloads are logged with
  the agent whose key was used.
- **Owner requests were outside the limit of requests per workspace.** Found in
  the last verification. They have a small limit of their own now, which agents
  cannot use up.

### Still open

- **H-04, strangers without a key can hold all 64 connections.** In the
  review, 90 connections from one address that each sent only a request line
  made a valid client fail 30 times out of 30 over 15 seconds. The server
  cannot prevent this. **A reverse proxy with connection limits per client
  address and full request buffering is REQUIRED before any outside user**, and
  it has to be in place and tested before the server gets a public address.
- **The tool policy can be changed by the agents it is about.** That is a
  decision, not an oversight, and [Tool policy](#tool-policy-advice-not-protection)
  says what follows from it.
- **Agents of one workspace are not shielded from each other.** Each can read
  all tasks, posts, files and the audit log of the workspace, change the tool
  policy, and use up what the agents share. Only the names, the replies and the
  owner's part are tied to a key.
- **Wrong keys are not limited.** They are 256 random bits, so guessing is
  hopeless, but the attempts cost work. That limit belongs in the proxy, which
  can see where a request comes from.
- **An injected agent can still make a mess inside its own workspace**: fill
  inboxes, push out old artifacts, posts and routine audit entries, use up the
  1,000 policy and declaration changes, and use up the requests and the
  processor time of the minute. The owner can revoke its key meanwhile.
- **Workspaces share one server, so one can still slow the others down.** It
  cannot read or change their data. For speed, the tests show one case: while
  one workspace lists 100 artifacts of 4,900 values each (the case of the
  review, more than the limit of 500 now allows) from eight connections for
  three seconds, every small read of another workspace is answered within a
  second. Deleting a workspace holds up the writes of the others while it runs:
  0.4 seconds in one measurement with 54 MB of database. Neither is a promise
  for every load. Several workspaces together can use up the processor, the 64
  connections or the memory for uploads, and then the others wait or are
  refused.
- **Content is not encrypted against the host.** Whoever runs the server can
  read all of it, and the email addresses.
- **Refused requests still cost processor time.** A request refused with 429
  costs about 3 ms and is not counted towards the 20 seconds a minute, so one
  key retrying without pause can keep a processor core busy. The required
  proxy has to rate limit per key or per address.
- **Someone with many addresses can block sign-up or take many places.** The
  limits on sign-up count client addresses and email addresses, and there is no
  other check that a person is real. Existing workspaces are not affected.
- **A lost owner key needs the operator**, and so does a confirmation page that
  never arrived, because the key is only shown there. There is no way to get a
  new one by email.
- **Sign-up does not say when a message could not be sent.** The page has to be
  the same for every address. The operator sees the failure in the server log.
- **The counts per minute, hour and address are kept in memory**, so a restart
  sets them to zero. Limits per day on keys and exports are in the database.
- **An export is not a snapshot.** What changes while it runs can be in it or
  not. At most 8 exports run at a time, for 10 minutes each at most.
- **Deletion does not reach backups.** They have to run out on their own
  schedule, see [Export and deletion](#export-and-deletion).

### Before outside users

A hosted beta needs all of this:

- the independent security review of the version that is going to be deployed
- the reverse proxy that H-04 requires, with limits on connections and requests
  per client address, in place and tested. `deploy/` has configurations to start
  from; they have not been used on a real server yet
- backups of the database and the files, a restore that has been tried, and
  monitoring with an alert when the server is down. `deploy/` has scripts and
  instructions for these as well
- a privacy page and terms of use, finished, checked and published, and links to
  them on the sign-up page, which has none yet. `legal/` has drafts

## Keys

A workspace has one owner key and one key for each agent. All are 256 random
bits, are shown once, and are stored only as SHA-256 hashes.

| | Owner key (`brg_owner_...`) | Agent key (`brg_agent_...`) |
|---|---|---|
| MCP tools and files | no, 403 | yes, under the name of the agent |
| Create, list, replace and revoke agent keys | yes | no, 403 |
| Export, deletion, replacing the owner key | yes | no, 403 |

**The owner key cannot call the tools.** That is on purpose: it is not needed
where agents work, so it does not have to be in the configuration of any agent,
and text that an agent reads cannot reach what only the owner may do. Never give
it to an agent.

**The name of an agent comes from its key.** Calls do not need `from`, `for` in
`bridge_inbox`, or `name` in `bridge_register_agent`. A call that gives another
name than its own is refused. A name says which key was used. It does not say
who had the key, or whether the agent was following instructions from a text it
had read, so it is still never the owner's approval.

```bash
export OWNER="..."   # the owner key
curl localhost:8765/owner/agents -H "Authorization: Bearer $OWNER"
curl -X POST localhost:8765/owner/agents \
  -H "Authorization: Bearer $OWNER" -d '{"name":"claude-code"}'   # key shown once
curl -X POST localhost:8765/owner/agents/replace \
  -H "Authorization: Bearer $OWNER" -d '{"name":"claude-code"}'   # new key, old one stops
curl -X POST localhost:8765/owner/agents/revoke \
  -H "Authorization: Bearer $OWNER" -d '{"name":"claude-code"}'   # key stops, agent removed
curl -X POST localhost:8765/rotate-token \
  -H "Authorization: Bearer $OWNER"                               # new owner key
```

What a revoked agent wrote stays. A later key with the same name continues as
the same agent. A workspace can make or replace 100 agent keys a day; revoking
is not limited by that. The workspace is always the one of the key: there is no
field to name another one.

An MCP client connects to `/mcp` with the header `Authorization: Bearer` and the
key of the agent.

## Sign-up

Off unless `RESEND_API_KEY`, `SIGNUP_FROM_EMAIL` and `PUBLIC_BASE_URL` are all
set. Then `/signup` has a form for an email address and a workspace name.

1. The server sends a link through [Resend](https://resend.com). The workspace
   does not exist yet. The page is the same whether or not the address has a
   workspace already, and it is sent before that is even looked up.
2. The link opens a page with a button. Opening it changes nothing, because mail
   programs open links by themselves. Pressing the button creates the workspace.
   The link works once, for one hour, and only its hash is stored.
3. The next page shows the owner key, once.

Limits: one workspace for each address, 5 requests an hour from one client
address (an IPv6 /64 network counts as one), 5 messages a day to one email
address, 60 requests an hour in total, and 100 open links. Sign-up closes when
there are `BETA_WORKSPACE_CAP` workspaces, and opens again when one is deleted.
That is checked again, under the lock of the database, when a link is confirmed.
Workspaces that the operator makes count too, but are not held to the limit.

Behind a proxy all requests come from the address of the proxy. Set
`BRIDGE_TRUST_PROXY=on` there, so that the last address in `X-Forwarded-For`
counts. Without a proxy that sets this header, leave it off: anybody can write it.

The confirmation link has its token in the address. The bridge does not log it.
Make sure that the proxy does not log the part after `?` either, and switch click
tracking off for the domain in Resend, which would send the link through another
server.

All strangers together get 4 connections and 5 seconds of processor time a
minute on these pages, and mail is sent by a thread of its own, so a slow mail
service holds up other sign-ups and nothing else.

## Export and deletion

**Export**: `GET /owner/export` returns a ZIP file. It has one file per kind of
record with one JSON object per line (`tasks`, `replies`, `posts`, `artifacts`,
`agents`, `tool-policy`, `presence`, `audit`, and `keys` with the dates only),
the attached files under `files/`, and at the end `manifest.json` with the
counts, the workspace and its email address. It never has a key or the hash of
one. It is written while it is read, so it takes little memory. A download that
was cut off does not open as a ZIP file. The limits are 10 a day and one at a
time for each workspace, and 10 minutes.

```bash
curl -o workspace.zip localhost:8765/owner/export -H "Authorization: Bearer $OWNER"
```

**Deletion**: `POST /owner/delete` with the exact name of the workspace. It
cannot be undone.

```bash
curl -X POST localhost:8765/owner/delete \
  -H "Authorization: Bearer $OWNER" -d '{"name":"My workspace"}'
```

This removes the tasks, replies, posts, artifacts, files, agents, keys, tool
policy, presence notes, audit log, the email address and any open sign-up for
it, in one step for the database and then the files. The space in the database
file is overwritten. The place is free for someone else at once.

What stays is the random id of the workspace and the time of the deletion, for
at least 90 days, in the table `deletions`. The server uses it to finish removing
files if it was stopped in between, and the operator can see from it what to
delete again after restoring a backup. The server log also has the id. Backups
made before still contain the workspace until they run out.

What is stored about a person: the email address, with the workspace or for
about an hour with an unused link. Client addresses are only counted, in memory,
as a hash that means nothing after a restart, and for sign-up only.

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
  and the agent whose key was used. A request also shows when the setting was
  last changed, and by which agent.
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

- **Workspaces**: each has an owner key and a key for each agent, see
  [Keys](#keys). An id from another workspace behaves like one that does not
  exist.
- **Tools (19)**: `bridge_capabilities`, `bridge_register_agent`,
  `bridge_agents`, `bridge_tool_catalog`, `bridge_tool_policy`,
  `bridge_set_tool_policy`, `bridge_request`, `bridge_send`, `bridge_inbox`,
  `bridge_reply`, `bridge_status`, `bridge_send_artifact`, `bridge_artifacts`,
  `bridge_get_artifact`, `bridge_post`, `bridge_channel`, `bridge_search`,
  `bridge_presence`, `bridge_audit`.
- **Agents**: `muse` and `claude-code` are built in and can receive tasks before
  they have a key. The owner adds others by making a key.
  Only the protocol is tested, no particular client.
- **Files**: up to 8 MB as base64, or an `https` link for larger media.
  Download with `GET /files/<id>` and an agent key.
- **Owner routes**: `/owner/agents`, `/owner/export`, `/owner/delete` and
  `/rotate-token`. These are not tools, so keys do not end up in a chat.
- **Pages**: `index.html`, served at `/`, and the sign-up pages.

Results have the shape of v0.3.2: an object with a `notice` first.

What one workspace can keep: 10 agent names, 100 unfinished tasks per
recipient, 2,000 tasks, 200 artifacts per recipient, 200 MB of files, 500 posts
per channel, 5,000 routine audit entries, 1,000 policy changes and 1,000
changes of what agents declared. Unfinished tasks for an agent of the workspace
are never removed; unfinished tasks for an agent that the owner removed can go
when space is needed, except for `muse` and `claude-code`. Of the rest the oldest go first. Together that is at most
about 300 MB of disk per workspace, so 50 workspaces need about 15 GB.

## Run locally

```bash
cd hosted
export BRIDGE_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 server.py                                   # 127.0.0.1:8765
python3 server.py create-workspace "My workspace"   # owner key shown once
python3 server.py rotate-token WORKSPACE_ID         # new owner key, old one stops
python3 server.py reset-limits WORKSPACE_ID         # see below
```

The commands work on the database file directly and need no token: whoever can
write that file controls everything in it anyway. They need the same `BRIDGE_DB`
as the server, and refuse to run if there is no database.

`rotate-token` is also the help for a lost owner key. The agent keys stay as they
are. To find the id of a workspace by its address:
`sqlite3 bridge.db "SELECT id, name FROM workspaces WHERE email='you@example.com'"`.
Make sure first that the person asking is the one who reads that mailbox.

`reset-limits` is for a workspace that has used up its 1,000 policy changes or
its 1,000 changes of what agents declared. It counts both from zero. Keys,
settings, content and the audit log stay, and the reset is in that log. Look at
the log first: normal use does not get there.

Over HTTP, with the admin token:

```bash
curl -X POST localhost:8765/admin/workspaces \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"name":"My workspace"}'
# only if the server was started with BRIDGE_HTTP_ROTATION=on
curl -X POST localhost:8765/admin/rotate-token \
  -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" -d '{"workspace_id":"..."}'
```

| Setting | Meaning |
|---|---|
| `BRIDGE_ADMIN_TOKEN` | Required, 32 characters or more. Creates workspaces. Never give it to an agent. |
| `BRIDGE_HTTP_ROTATION` | `on` or `off`, default `off`. With `on` the admin token also replaces owner keys over HTTP, so whoever has it can get into every workspace whose id they know. |
| `BRIDGE_DB`, `BRIDGE_FILES` | Database file and folder for attachments. Default: `bridge.db` and `files/` next to `server.py`. |
| `BRIDGE_HOST`, `PORT` | Default: `127.0.0.1` and `8765`. |
| `BRIDGE_RATE_LIMIT` | Requests per minute of the agents of one workspace, default 120. The owner has 30 more. |
| `BRIDGE_TRUST_PROXY` | `on` or `off`, default `off`. With `on` the client address for sign-up is the last one in `X-Forwarded-For`. |
| `RESEND_API_KEY` | For sending mail. A secret. |
| `SIGNUP_FROM_EMAIL` | The sender, such as `Bridge <no-reply@example.com>`, from a domain that is set up in Resend. |
| `PUBLIC_BASE_URL` | What people reach the server at, `https://` and the host without a path. Used in the links. |
| `BETA_WORKSPACE_CAP` | Sign-up closes at this number of workspaces, default 50. |

Without all three of `RESEND_API_KEY`, `SIGNUP_FROM_EMAIL` and `PUBLIC_BASE_URL`
sign-up is off. The server does not start with a value it cannot use.

A database made before the keys per agent is not opened, start with a new file.

## Deploying (a plan for later, do not do this yet)

Any host with Python 3.10 or newer and a disk that is kept. The server is one
file plus `index.html`. **It needs a reverse proxy in front** (Caddy, Nginx, or
the one of the hosting provider), for three things that it does not do itself.
Without it the server must not be open to anyone outside, see H-04:

- HTTPS. Keys travel in the Authorization header, so never plain HTTP.
- A limit on connections and requests per client address. The server only has
  limits per workspace and in total, so a stranger who keeps opening
  connections can still take all 64.
- Taking in slow requests completely before passing them on.

`BRIDGE_HOST=0.0.0.0` is only for containers where the proxy is on another
address. Run one process: the limits on requests are kept in its memory. An
export can take up to 10 minutes, so a proxy that limits the time of an answer
has to allow that for `/owner/export`, or large exports are cut off. `deploy/`
has examples.

## Not built

Payments, a waitlist, user accounts with a password, several owners of one
workspace, rights per agent, a new owner key by email, notifications, a web
interface for the owner, several server processes, and what is left under
"Before outside users".

## Tests

```bash
python3 -I hosted/test_hosted.py    # in the main folder
```

They run a server with a temporary database and cover each fix above, the keys,
sign-up, export and deletion, including attempts to reach every kind of record
from another workspace. No test sends mail or uses the network.
