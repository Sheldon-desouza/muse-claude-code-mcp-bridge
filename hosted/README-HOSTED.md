# muse-claude-code-mcp-bridge, hosted version (v0.4.0)

## Not deployed, work in progress

This version does not run anywhere. It is published so that the design can be
read. Do not put it on the internet for other people yet: the list under
"Before outside users" comes first. For a version to use, see `server.py` and
`README.md` in the main folder.

A security review of the first v0.4.0 found thirteen problems, B-01 to B-13. A
second review, of the fixes, found fifteen more, H-01 to H-15. This is where
they stand. What was added since then, keys per agent, sign-up, export and
deletion, had a third review. The changes made in answer to it, and the
[blocking](#blocking) added after it, have tests but have not been reviewed yet.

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
  take 48 MB together, counted as received. After that large ones get a 503,
  small ones still pass. Working on a request takes up to about ten times its
  size, so only four tool calls are worked on at once, of these one large one.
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
- **Blocking does not stop everything.** An address that keeps sending wrong keys
  is blocked, but somebody with many addresses, or who stays below the limits, is
  not. Keys are 256 random bits, so guessing is hopeless either way.
  [Blocking](#blocking) has the full list of what it cannot do.
- **Whoever holds one agent key of a workspace can get that workspace
  suspended**, by misusing the key until it is blocked for the third time. The
  owner can revoke the key before that, and the operator can lift the suspension.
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
  key retrying without pause can keep a processor core busy. That holds for a
  blocked key or address as well. The required proxy has to rate limit per key or
  per address.
- **Someone with many addresses can still block sign-up or take places.** This
  was only reduced. A domain with a catch-all mailbox still gets 3 workspaces,
  and many domains and networks can take the 10 new places of a day and use up
  the 80 messages. There is no other check that a person is real.
- **A stranger can still use up the sign-up messages of one mailbox.** Three
  networks can use up its 5 a day. Forms of an address other than `+` and Gmail
  dots are not recognised as the same mailbox.
- **If the whole disk is lost, withdrawals since the last copy of the journal are
  lost with it**, so deleted workspaces and withdrawn keys could return after a
  restore.
- **A key can be withdrawn without the owner asking for it, in one rare case:**
  if the process stops after the journal line and before the database is saved,
  the next start does what the line says, and the owner may need the operator.
- **A suspended owner cannot export or delete.** The operator has to lift the
  suspension, or delete the workspace.
- **The owner's email address cannot be changed.**
- **Memory use has not been measured on Linux.** See `deploy/README-DEPLOY.md`;
  one measurement on macOS was above the limit set for the service.
- **The proxy configurations have never been run.**
- **A lost owner key needs the operator**, and so does a confirmation page that
  never arrived, because the key is only shown there. There is no way to get a
  new one by email.
- **Sign-up does not say when a message could not be sent.** The page has to be
  the same for every address. The operator sees the failure in the server log.
- **The counts per minute, hour, address and mailbox are kept in memory**, so a
  restart sets them to zero, the daily download count included, and so is what
  was counted towards a block. The daily limits on keys, exports and new
  workspaces in all are in the database, and so are blocks and strikes.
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
- a privacy page and terms of use, finished, checked and published, with their
  addresses set in `PRIVACY_URL`, `TERMS_URL` and `TERMS_VERSION`. `legal/` has
  drafts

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

Off unless `RESEND_API_KEY`, `SIGNUP_FROM_EMAIL`, `PUBLIC_BASE_URL`,
`PRIVACY_URL`, `TERMS_URL` and `TERMS_VERSION` are all set. For a trial,
`BRIDGE_SERVE_DRAFT_TERMS=on` takes the place of the last three and shows the
drafts in `legal/` at `/privacy` and `/terms`.

1. `/signup` has a form for an email address and a box to tick: agreement to the
   terms, with links to both pages and their version. The server sends a link
   through [Resend](https://resend.com). The workspace does not exist yet. The
   page is the same whether or not the address has a workspace already, and it is
   sent before that is even looked up.
2. The link opens a page that asks for the name of the workspace, with the box
   again, so the name comes from whoever reads the mailbox. Opening the link
   changes nothing, because mail programs open links by themselves. Pressing the
   button creates the workspace. The link works once, for one hour, and only its
   hash is stored.
3. The next page shows the owner key, once.

The address as typed is stored with the workspace, with a simplified form of it
(without capitals and without what follows a `+`; for Gmail without dots), the
time of agreement and the version agreed to.

Limits:

- requests: 5 an hour and 10 a day per IPv4 address or IPv6 /56 network, 20 a day
  per IPv4 /24 or IPv6 /48, 60 an hour in all, 100 open links
- messages a day: 5 per mailbox, of which 2 asked for from one network; 10 per
  mail domain, except large mail providers; 80 in all (`SIGNUP_MAILS_PER_DAY`)
- new workspaces: 1 per mailbox; 3 per mail domain, except large providers; 3 a
  day per network; 10 a day server-wide (`BETA_NEW_PER_DAY`)
- sign-up closes at `BETA_WORKSPACE_CAP` workspaces, default 50, and opens again
  when one is deleted. Workspaces that the operator makes count too, but are not
  held to the limit

If the mail service answers that there are too many messages, or fails 5 times in
a row, mail stops for an hour and the log has a line starting with `ALERT`.

Behind a proxy all requests come from the address of the proxy. Set
`BRIDGE_TRUST_PROXY=on` there, so that the last address in `X-Forwarded-For`
counts. Without a proxy that sets this header, leave it off: anybody can write it.

The confirmation link has its token in the address. The bridge does not log it.
Make sure that the proxy does not log the part after `?` either, and switch click
tracking off for the domain in Resend, which would send the link through another
server.

All strangers together get 4 connections and 5 seconds of processor time a
minute on these pages, and mail is sent by a thread of its own, so a slow mail
service holds up other messages and nothing else.

## Emails to the owner

When email is set up, the owner of a workspace made by sign-up gets a short fixed
message when, over HTTP, the owner key is replaced, an export starts or the
workspace is deleted, and when the workspace is suspended automatically: at most
3 a day of each kind for one workspace, and 20 a day of each kind in all.
Commands on the server send nothing, so a suspension by the operator is not
announced. A message that cannot be sent does not stop the action.

## Export and deletion

**Export**: `GET /owner/export` returns a ZIP file. It has one file per kind of
record with one JSON object per line (`tasks`, `replies`, `posts`, `artifacts`,
`agents`, `tool-policy`, `presence`, `audit`, `strikes`, and `keys` with the
dates only),
the attached files under `files/`, and at the end `manifest.json` with the
counts, the workspace and its email address. It never has a key or the hash of
one. It is written while it is read, so it takes little memory. A download that
was cut off does not open as a ZIP file. The limits are 10 a day and one at a
time for each workspace, 8 at once on the server, and 10 minutes each.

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
policy, presence notes, audit log and the email address, in one step for the
database and then the files. The space in the database file is overwritten. The
place is free for someone else at once. Backups made before still contain the
workspace until they run out.

What is stored about a person: the email address and its simplified form, with
the workspace or, for about an hour, with an unused link. For the sign-up limits,
client addresses and mailboxes are only counted, in memory, as salted hashes that
mean nothing after a restart. For blocking, a salted hash of the address of
somebody who was blocked is in the database for up to 7 days after the last
block, see [Blocking](#blocking).

## Journal of withdrawals

So that putting back a backup does not bring back what was removed, each
deletion, key revocation, key replacement, suspension and unsuspension is also a
line in a file outside the database (`BRIDGE_JOURNAL`). It holds random
workspace ids, SHA-256 hashes of old and new random keys, times and the kind of
action. No names, addresses or content. The line is written to disk before the
database is saved; if it cannot be written, nothing is done. Lines older than 90
days are removed, at a start or once a day.

At each start, and once a day, the server applies the journal. It refuses to
start if the journal is missing, belongs to another database, or the database was
last used before the journal reaches back. `deploy/restore.md` has the steps.

## Suspension

The operator can suspend a workspace, and the server does it by itself after
repeated misuse of its agent keys, see [Blocking](#blocking). Every key, the
owner's too, then gets a 403 that says so. Nothing is removed. The owner cannot
export or delete until the operator lifts the suspension; the operator can delete
the workspace.

## Blocking

The server counts what no honest client does often, and blocks whoever goes on
with it. These are the defaults; all numbers are [settings](#run-locally).

| Who | What is counted, within 10 minutes | Limit | What follows |
|---|---|---|---|
| An address | Wrong or malformed keys, wrong confirmation links, wrong admin tokens | 20 | Blocked for 15 minutes, then 1 hour, then 24 hours each time |
| An address | These and other refused requests: no key at all, paths that do not exist, forms that are too large or unreadable, methods that are not supported, requests over the sign-up limits | 100 | The same |
| An agent key | An id that belongs to another workspace, or `from` with another agent's name | 10 with one key, 30 with all keys of the workspace | The key is blocked for 15 minutes, then 1 hour; the third time **the workspace is suspended** and its owner emailed |
| An agent key | Ids or names that match nothing, requests that go on after a 429 | 200 | The key is blocked for 15 minutes, then 1 hour each time; never a suspension |

An address is one IPv4 address or an IPv6 /56. A blocked caller gets a 429 with
`Retry-After`, before its request body is read. Requests during a block are not
counted, so they do not make it longer, and no block is longer than 24 hours. After 7
days without a new block the count of blocks starts again from nothing. What
browsers and MCP clients ask for by themselves, such as `/.well-known/` and
`/favicon.ico`, is not counted.

**Nobody can shut a workspace out without one of its keys.** A valid key works
from a blocked address, because an outsider can share the address of an honest
user: an office, a mobile network, a host of agents. Wrong keys, sign-ups and ids
aimed at a workspace count only against whoever sends them. The owner key is
never blocked, only suspended with its workspace, so the owner can always revoke
or replace an agent key that was blocked.

**Answers do not say whether an id exists.** The answer to an id of another
workspace is the same, byte for byte, as to one that does not exist, and takes the
same work. The audit log, which agents can read, does not say it either. Only the
operator sees what was counted.

**Getting out of a block:**

- *An address*: wait, or ask the operator.
- *An agent key*: `GET /owner/agents` shows `blocked_until` and `bridge_audit` has
  an entry `block-key`. Find out what the agent does wrong, then wait, or replace
  its key with the owner key: the new key works at once. The blocks already
  counted for the workspace stay for 7 days, whatever its keys are.
- *A suspended workspace*: only the operator can lift it, with
  `unsuspend-workspace`. That also lifts the blocks of its keys and forgets what
  was counted.

The operator has `list-blocks`, `unblock` (an id from the list, an address or a
workspace id) and `clear-blocks`. A running server notices within a few seconds.
Blocks and suspensions are in the server log with the counts and without any key
or address. Those of a workspace are also in its audit log.

**What is stored:** for each blocked address a salted hash of the address or /56,
the number of blocks, the times and the counts, in the database, removed at the
latest 7 days after the last block began. At most 10,000 are kept. The salt is a
file of its own, by default `block-salt` next to the journal, and belongs in no
backup. If it is lost, all blocks of addresses end; blocks of keys stay. Backups of
the database hold these rows until they run out.

**What it cannot do:**

- It needs to know the client address. Behind a proxy that takes
  `BRIDGE_TRUST_PROXY=on`. Without it, and for every address of this machine or a
  private network, no address is blocked, and the server says so when it starts.
  With it, the header counts only from a proxy on this machine or in a private
  network, so a proxy with a public address does not work with this.
- Somebody with many addresses, or who stays below the limits, is not blocked.
- Other people at a blocked address cannot open the sign-up page or the home page
  until the block ends. A web page that somebody opens can also send wrong
  requests from that person's address. Keys go on working in both cases.
- Whoever holds an agent key of a workspace, stolen or not, can bring about its
  suspension.
- A key that is blocked after about 10 tries and not after 200 can conclude that
  ids it tried exist somewhere. Ids are random, and each such answer costs one of
  the three blocks.
- Agent names are not unique, so naming an agent that only another workspace has
  counts as a name that matches nothing.
- It does not take the load off the server: the proxy limits are still needed.
- The owner can delete the workspace before the third block and sign up again,
  within the sign-up limits.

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
recipient, 2,000 tasks, 200 artifacts per recipient, 75 MB of artifacts, texts
and files together (`BRIDGE_ARTIFACT_MB`), 500 posts per channel, 5,000 routine audit entries, 1,000 policy changes and 1,000
changes of what agents declared. Unfinished tasks for an agent of the workspace
are never removed; unfinished tasks for an agent that the owner removed can go
when space is needed, except for `muse` and `claude-code`. Of the rest the oldest go first. Together that is an estimated
133 MB of disk per workspace at most, so 50 workspaces need about 7 GB, before
backups. A workspace can also download 1 GB a day, exports not counted.

## Run locally

```bash
cd hosted
export BRIDGE_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
python3 server.py                                   # 127.0.0.1:8765
python3 server.py create-workspace "My workspace"   # owner key shown once
python3 server.py rotate-token WORKSPACE_ID         # new owner key, old one stops
python3 server.py reset-limits WORKSPACE_ID         # see below
python3 server.py list-workspaces [EMAIL]           # ids, sizes, mail domain
python3 server.py suspend-workspace WORKSPACE_ID    # refuse every key, keep data
python3 server.py unsuspend-workspace WORKSPACE_ID  # lifts its blocks as well
python3 server.py list-blocks                       # who is blocked, and why
python3 server.py unblock ID_OR_ADDRESS             # from list-blocks, or a workspace id
python3 server.py clear-blocks                      # all blocks; suspensions stay
python3 server.py delete-workspace WORKSPACE_ID     # cannot be undone
python3 server.py apply-journal                     # as every start does
python3 server.py new-journal                       # only if the journal is lost
```

The commands work on the database file directly and need no token: whoever can
write that file controls everything in it anyway. They need the same
`BRIDGE_DB`, `BRIDGE_FILES` and `BRIDGE_JOURNAL` as the server, refuse to run if
there is no database or journal, and send no email.

`rotate-token` is also the help for a lost owner key. The agent keys stay as they
are. To find the id of a workspace by its address:
`python3 server.py list-workspaces you@example.com`.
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
| `BRIDGE_JOURNAL` | Journal of withdrawals. Default: `withdrawn.jsonl` next to the database; in production keep it in a folder of its own. |
| `BRIDGE_ARTIFACT_MB` | Artifacts one workspace can keep, texts and files together: 10 to 10000, default 75. |
| `BRIDGE_BACKUP_DAYS` | Days after which backups are gone, as the pages and messages say: 1 to 80, default 35. |
| `BRIDGE_HOST`, `PORT` | Default: `127.0.0.1` and `8765`. |
| `BRIDGE_RATE_LIMIT` | Requests per minute of the agents of one workspace, default 120. The owner has 30 more. |
| `BRIDGE_TRUST_PROXY` | `on` or `off`, default `off`. With `on` the client address, for sign-up and for blocking, is the last one in `X-Forwarded-For`. |
| `BRIDGE_BLOCK_WINDOW_MINUTES` | How long things are counted together for a [block](#blocking): 1 to 1440, default 10. |
| `BRIDGE_BLOCK_GUESSES` | Wrong keys, links and admin tokens before an address is blocked: 5 or more, default 20. |
| `BRIDGE_BLOCK_BAD_REQUESTS` | Refused requests of all kinds before an address is blocked: 20 or more, default 100. |
| `BRIDGE_BLOCK_PROBES` | Ids of other workspaces and names of other senders before an agent key is blocked: 3 or more, default 10. Three times as many for a whole workspace. |
| `BRIDGE_BLOCK_MISSES` | Ids that match nothing and requests after a 429 before an agent key is blocked: 20 or more, default 200. |
| `BRIDGE_BLOCK_STEPS` | Minutes of the first, second and every further block, default `15,60,1440`. At most 1440 each. Keys only use the first two. |
| `BRIDGE_BLOCK_QUIET_DAYS` | Days without a new block after which earlier ones are forgotten: 1 to 7, default 7. |
| `BRIDGE_BLOCK_ALLOW` | Addresses or networks, with commas between them, that are never counted or blocked. For the operator's own. Default: none. |
| `BRIDGE_BLOCK_SALT` | File with the salt for the hashes of blocked addresses. Default: `block-salt` next to the journal. Keep it out of the backups. |
| `PRIVACY_URL`, `TERMS_URL`, `TERMS_VERSION` | The pages people agree to (`https://`) and their version, stored with each workspace. |
| `BRIDGE_SERVE_DRAFT_TERMS` | `on` or `off`, default `off`. Shows the drafts instead; the three settings above must then be empty. |
| `RESEND_API_KEY` | For sending mail. A secret. |
| `SIGNUP_FROM_EMAIL` | The sender, such as `Bridge <no-reply@example.com>`, from a domain that is set up in Resend. |
| `PUBLIC_BASE_URL` | What people reach the server at, `https://` and the host without a path. Used in the links. |
| `BETA_WORKSPACE_CAP` | Sign-up closes at this number of workspaces, default 50. |
| `BETA_NEW_PER_DAY` | New workspaces by sign-up in 24 hours, default 10. |
| `SIGNUP_MAILS_PER_DAY` | Sign-up messages in 24 hours, default 80. |

Without the settings listed under [Sign-up](#sign-up), sign-up is off. The server does not start with a value it cannot use.

A database made before the keys per agent, or before blocking, is not opened, start with a new file.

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
workspace, rights per agent, a new owner key by email, a change of email
address, notifications beyond the four messages to owners, a web
interface for the owner, several server processes, and what is left under
"Before outside users".

## Tests

```bash
python3 -I hosted/test_hosted.py    # in the main folder
```

They run a server with a temporary database and cover each fix above, the keys,
sign-up, export, deletion and blocking, including attempts to reach every kind of
record from another workspace. No test sends mail or uses the network.
