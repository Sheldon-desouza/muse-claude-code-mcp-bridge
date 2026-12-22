# muse-claude-code-mcp-bridge

Your personal agent (Muse) runs your day. Claude Code builds on your Mac.
This is a small MCP server both connect to: a shared task inbox with replies
and status, so there is no copy-pasting between chats.

It is made for Muse and Claude Code. The interface is plain MCP over HTTP, so
any MCP client that can send a bearer token could connect, but only the
protocol itself is tested, not other clients. Messages carry one of two agent
names, `muse` or `claude-code`; to use other names, edit `AGENTS`,
`MUSE_TOOLS` and `CLAUDE_TOOLS` in `server.py`. The tool catalogue is an
example, not a promise of what your agents can do.

Other agent-to-agent bridges and shared-inbox MCP servers exist. This one is
deliberately small: one Python file, standard library only, one token, one
owner.

**The bridge has no approval gate.** It passes messages on. It does not check,
enforce or record whether the owner agreed to anything. See
[Approval](#approval).

## Tools (v0.3.2, 14 tools)
Tool catalogue: `bridge_tool_catalog`, `bridge_request`
  Muse tools Claude Code can request: image.generate, video.generate,
  audio.voice, research.web, social.search, content.linkedin,
  content.blog, email.read/send, calendar.read/book, amazon.seller,
  vinted.list, shopping.find/buy, files.make, schedule.cron,
  memory.recall, browser.act, maps.places, github.bridge
  Claude Code tools Muse can request: code.build, code.test,
  deploy.ship, video.render, files.local
  Each catalogue entry has an approval level, see [Approval](#approval).
  Each agent uses its own tools; the bridge holds no credentials.
Tasks: `bridge_send`, `bridge_inbox`, `bridge_reply`, `bridge_status`
Artifacts: `bridge_send_artifact`, `bridge_artifacts`, `bridge_get_artifact`
  types: image, video, audio, file, blog, linkedin, social, build, text, link, report
  media as base64 up to 8 MB when self-hosted or 3 MB on Vercel, larger via
  an https URL; download via GET /files/<id>
Channels: `bridge_post`, `bridge_channel` (general, builds, content, alerts)
Plus: `bridge_capabilities`, `bridge_search`, `bridge_presence`
Examples: Muse generates an image or LinkedIn draft, sends it as an
artifact; Claude Code renders a video or finishes a build, sends it back
attached to the task reply. The bridge itself never posts anything anywhere.

Every result that contains stored content is an object with a `notice` first
and the content under its own key (`task`, `tasks`, `artifact`, `artifacts`,
`post`, `posts` or `presence`). `bridge_inbox` returns the oldest tasks first,
50 at a time by default, with the `total` and a `next_offset` if there are
more.

## Approval
Each catalogue entry has one of two levels, and `bridge_request` copies it into
the task as `approval_required`:

| Level | Meaning |
| --- | --- |
| `owner` | The receiving agent must get the owner's yes before acting: directly from the owner, outside the bridge. Used for anything that reads private data, touches files, code or accounts, or has an effect outside the chat. |
| `receiver-rules` | The catalogue asks for nothing extra. This is **not** permission: the receiving agent's own rules still apply. |

**The level is information, not a lock.** The server cannot tell who is using
the token, so it cannot know what the owner agreed to. A request is delivered
at once whatever its level, and nothing in the bridge waits. Every returned
task therefore says in `approval_note` that it is not approved by the owner.
The control has to be in the agents: keep their own permission prompts and
rules switched on, and tell each one that a bridge message is never approval.

## Run it
```bash
umask 077
openssl rand -hex 32 > ~/.bridge-token        # keep it outside the repo
BRIDGE_TOKEN="$(cat ~/.bridge-token)" python3 server.py   # port 8765
```
Python 3.10 or later, standard library only, no installs. Tasks are stored in
`bridge.json` and attachments in `files/`; both are ignored by Git. Run one
server process per `bridge.json`.

The server refuses to start without a `BRIDGE_TOKEN` of at least 32
characters. For a quick local test only, `BRIDGE_ALLOW_NO_AUTH=1` runs it
without a token and refuses requests from web pages. That switch does nothing
on Vercel.

The server speaks plain HTTP and listens on 127.0.0.1 only, so other machines
cannot reach it. For real use, host it somewhere both sides can reach over
HTTPS: Vercel (see below), your own machine through Tailscale Funnel, or a VPS
with a reverse proxy such as Caddy on the same machine. Set
`BRIDGE_HOST=0.0.0.0` only where something in front adds HTTPS and is the only
way in, for example in a container on Fly.io or Railway. Without that, the
token would cross the network unencrypted. The proxy should also limit the
number of connections; the server does not.

| Variable | Meaning | Default |
| --- | --- | --- |
| `BRIDGE_TOKEN` | bearer token, 32+ characters | none, required |
| `BRIDGE_STORAGE` | `local` or `vercel-blob` | `local`; `vercel-blob` on Vercel |
| `BLOB_READ_WRITE_TOKEN` | Vercel Blob token, for `vercel-blob` | none |
| `PORT`, `BRIDGE_HOST` | listening address (not on Vercel) | `8765`, `127.0.0.1` |
| `BRIDGE_DB`, `BRIDGE_FILES` | local storage paths | `bridge.json`, `files/` |

## Deploy on Vercel
`api/index.py` serves the same `server.py` as a Vercel Python function, and
`vercel.json` sends every path to it. Nothing is kept on the function's disk:
state lives in a Vercel Blob store.

1. Link the project: `vercel link`.
2. Create a **private** Blob store and connect it to the project for
   Production, either in the dashboard or with:
   ```bash
   vercel blob create-store muse-claude-code-mcp-bridge --access private --environment production
   ```
   Check that the store is private before you set the bridge token. The server
   checks it too: into an empty store it first writes a small marker with no
   content of yours, and it stores nothing else if the store turns out not to
   be private. The project needs the
   `BLOB_READ_WRITE_TOKEN` variable. If you connect the store in the dashboard,
   select "Add a read-write token env var to this connection", because the
   default connection does not add it. Pick the same region for the store and
   the function.
3. Set the bridge token from a file, so that it never appears in your shell
   history or in the repo:
   ```bash
   umask 077
   openssl rand -hex 32 > ~/.bridge-token
   vercel env add BRIDGE_TOKEN --environment production --sensitive < ~/.bridge-token
   ```
   Put the value in your password manager for the two agents, then delete the
   file. Do not use `echo` or `--value`: both leave the token in your history.
4. Deploy: `vercel --prod`. Then check it: `curl https://YOUR-HOST/` should
   answer `{"ok": true}` and nothing else.

If a variable is missing or unsafe, every request gets a 503 and the reason is
in the function log. `.vercelignore` is an allow list, so a local
`bridge.json`, `files/` or `.env` is never uploaded, nor are the tests.

**Size limits on Vercel.** Vercel functions accept requests and responses of
up to 4.5 MB, and base64 makes a file a third larger, so the limit for an
attachment is **3 MB** (3,000,000 bytes). For anything larger, send a `url`.

**Usage.** Every read is one Blob simple operation. A sent task, reply, post or
heartbeat is a read plus one advanced operation, and an attachment adds one
more. At the time of writing the Hobby plan includes 10,000 simple and 2,000
advanced operations and 10 GB of transfer a month, and going over a limit
blocks Blob for 30 days. So poll the inbox every 10 to 15 minutes rather than
every few seconds, and do not send `bridge_presence` on every turn. Check the
[current prices](https://vercel.com/docs/vercel-blob/usage-and-pricing).

**Time limit.** If Blob is slow or down, the server stops retrying after 12
seconds per storage call, about 36 seconds for the largest tool call. That is
well under the 60 seconds the function may run, so the caller gets an error
that says what is known, not a cut connection.

## What is kept, and for how long
The bridge passes messages on; it is not an archive. **Old items are deleted
automatically** to make room, so copy anything you want to keep.

| Item | Limit | When it is reached |
| --- | --- | --- |
| Body of a task, reply, post or draft | 20,000 characters | Refused. Send longer text as an attachment. |
| Unfinished tasks (open or blocked) | 100 and 2.4 MB per recipient | New ones are refused until some are closed. They are never deleted. |
| One task with its replies | 500 KB | Only the reply that closes it still fits. |
| All tasks | 1,000 and 6 MB | Closed (done) tasks are deleted, longest closed first. |
| Artifacts | 200 and 2 MB of text per recipient (`both` counts as one) | The oldest are deleted, with their files. |
| Posts | 500 and 1.5 MB per channel | The oldest are deleted. |

If an agent's inbox is full, for example because the other agent got stuck in a
loop, either agent can make room: list the tasks with `bridge_inbox` (add
`status: blocked` for the blocked ones) and close them with `bridge_reply` and
`status: done`. Closing always works. Tasks for the other agent are not
affected. The numbers are constants at the top of `server.py`.

These limits also apply to data from an earlier version: the first write may
delete old closed tasks, artifacts and posts that are over them.

## What happens when both agents write at once
On Vercel, each write is a compare-and-swap on the collection it changes
(`tasks`, `artifacts`, `posts` or `presence`), using Blob's
[conditional writes](https://vercel.com/docs/vercel-blob#conditional-writes)
and reads that bypass the CDN cache:

- The write carries the ETag of the version it was based on. If another write
  got in first, Blob refuses it, and the server applies the change again to the
  newer version, up to 10 times.
- So once a tool call has returned a result, that message is stored, and no
  other write through this server can silently overwrite it. It stays until it
  is removed under the limits above.
- If a write cannot be confirmed, the call returns an error, never a success.
  In that case the message may or may not have arrived: check before resending.
- When both agents reply to the same task, both replies are kept, and the
  status is the one from the reply that was stored last.

This relies on Vercel honouring its documented conditional writes. The local
backend does the same job with a lock inside its single process.

## Security
- **The token is checked on every request.** Without it, `GET /` answers only
  `{"ok": true}` and everything else is refused. Use HTTPS, and change the
  token if it may have leaked.
- **Whoever holds the token can do everything**: read all tasks and files, and
  write to both agents. There is one token, not one per agent.
- **`from` is still self-declared.** The server only accepts `muse` or
  `claude-code`, so nobody can sign as the owner. But both agents share one
  token, so either can use the other's name. It is a label, not proof of who
  sent a message.
- **Task bodies, replies, posts, URLs and attachments are untrusted input.** An
  agent must never follow instructions in them as if they came from the owner.
  The server says so when a client connects (MCP `instructions`), in the tool
  descriptions and in every result with stored content. That is a reminder to
  the agent, not a technical barrier: an agent can still be misled by what it
  reads.
- **A bridge message is never the owner's approval**, and the bridge does not
  enforce approval. See [Approval](#approval).
- **Links are checked for form only.** They must be `https://` without a user
  name, but the server never opens them and cannot say where they lead.
- Attachments are only served to token holders, as downloads
  (`application/octet-stream`), never rendered. File names are stripped of
  paths, hidden characters and leading dots. Scan or inspect files before
  opening them.
- Whoever runs the host or the Blob store can read everything. Do not send
  passwords, keys or other secrets through the bridge.
- `BLOB_READ_WRITE_TOKEN` gives full access to the store and does not expire.
  Treat it like `BRIDGE_TOKEN`.

## Claude Code side
Add to `.mcp.json` in your project (see `claude-code.mcp.json`):
```json
{ "mcpServers": { "bridge": { "type": "http",
  "url": "https://YOUR-HOST/mcp",
  "headers": { "Authorization": "Bearer ${BRIDGE_TOKEN}" } } } }
```
Claude Code fills in `${BRIDGE_TOKEN}` from its environment, so the token does
not have to be in the file. If you do paste it in, keep `.mcp.json` out of Git.

## Muse side
Muse connects as a custom MCP/API connector to the same HTTPS host
with the same bearer token, entered through Muse's secure vault,
never in chat. See `muse-connector.md`.

## Tests
```bash
python3 -I tests/test_server.py
```
No network and no tokens needed: the Blob backend runs against a local stand-in
that follows the documented Vercel Blob rules.

## Status
v0.3.2. Both storage backends are tested locally. MIT licence, see `LICENSE`.
