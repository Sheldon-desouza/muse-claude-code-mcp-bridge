# muse-claude-code-mcp-bridge, hosted version (v0.4.0)

## Work in progress, not production ready, do not deploy

This is an experiment, published so that the design can be read. Do not put it
on the internet and do not store anything real in it. A security review of
v0.4.0 found the problems below, and **none of them is fixed yet**. Where the
rest of this file sounds more confident than this list, the list is right. For
a version to use, see `server.py` and `README.md` in the main folder.

- **B-01, critical: an agent can approve its own request.** Agents and owner
  share one token, and the caller says who is approving. An agent can ask for
  approval and then grant it in the owner's name, so the approval step gives
  no protection. It needs a separate credential for the owner.
- **B-02, high: anyone can tie the server up without a token.** The request
  body is read before the token is checked, with no size limit and no timeout.
- **B-03, medium: attachments are decoded before their size is checked**, and
  invalid base64 is not refused.
- **B-04, medium: arguments are not validated.** The published schemas are not
  enforced: any text is accepted as a task status, text has no length limit,
  and a negative `limit` means no limit.
- **B-05, medium: agents can replace each other's registration**, including
  the list of what the other agent can do.
- **B-06, medium: the audit log is incomplete and can be misled.** Failed calls
  are not logged, and the name in each entry is whatever the caller claimed.
- **B-07, medium: tokens cannot be changed or withdrawn**, and there is one per
  workspace, not one per agent.
- **B-08, low: internal error text is shown to callers**, and a malformed
  Content-Length header ends in a dropped connection.
- **B-09, low: the admin token is weakly protected.** The comparison is not
  constant time, a short token is accepted, and wrong guesses are not limited.
- **B-10, low: downloads lack the headers** that stop a browser from
  displaying them as a page.
- **B-11, low: the database file can be read by other users of the machine**,
  and the server listens on every network interface.
- **B-12, low: the version and the list of tools are shown without a token.**
- **B-13, for information: agents are not told that content is untrusted** in
  the tool descriptions. The other v0.3.2 fixes on approval wording, sender
  names and untrusted content are missing here too.

Multi-workspace upgrade of the single-user bridge. Stdlib Python only,
SQLite storage, same style of MCP JSON-RPC interface (`POST /mcp`, `bridge_*`
tools). Results still have the older v0.3.0 shape, without a `notice`.

## What is built

- **Workspaces**: each gets its own bearer token (`brg_...`). Only the
  SHA-256 hash is stored. Every table carries `workspace_id` and every
  query is scoped by it: token A cannot read workspace B's tasks,
  artifacts, approvals, files or audit log (tested).
- **Agent registry**: `bridge_register_agent(name, kind, capabilities)`,
  `bridge_agents`. Any agent name is accepted, capabilities are free-form
  ids. Only the protocol is tested, no particular client.
- **Tools (21)**: capabilities, register/list agents, tool catalog,
  tool requests, tasks (send/inbox/reply/status), artifacts
  (image/video/audio/file/blog/linkedin/social/build/text/link/report,
  8MB base64 or URL, `GET /files/<id>` download), channels, search,
  presence, approval gates, audit log.
- **Approval gates**: `bridge_request_approval` creates a pending
  approval for a risky action; `bridge_approvals` lists pending;
  `bridge_approve` / `bridge_reject` decide. The bridge never executes
  the action. Not reliable yet, see B-01.
- **Audit log**: successful tool calls recorded per workspace
  (`bridge_audit`), see B-06.
- **Rate limit**: per token, default 120 requests/minute
  (`BRIDGE_RATE_LIMIT`), returns HTTP 429.
- **Landing page**: `index.html`, served at `/`. A static draft that says
  this is work in progress; hosting and prices are marked planned.

## Run locally

```bash
cd hosted
BRIDGE_ADMIN_TOKEN=choose-a-long-secret python3 server.py   # port 8765
python3 server.py create-workspace "My workspace"           # token shown once
# or: curl -X POST localhost:8765/admin/workspaces \
#       -H "Authorization: Bearer $BRIDGE_ADMIN_TOKEN" \
#       -d '{"name":"My workspace"}'
```

Connect an MCP client with header `Authorization: Bearer brg_...`
pointing at `https://YOUR-HOST/mcp`.

Env: `PORT`, `BRIDGE_DB` (default `bridge.db`), `BRIDGE_FILES`
(default `files/`), `BRIDGE_ADMIN_TOKEN`, `BRIDGE_RATE_LIMIT`.

## Deploy (a plan for later, do not do this yet)

Any host that runs Python 3.10+ with a persistent disk. The server is
one file, no dependencies.

- **Fly.io**: `fly launch` with a Dockerfile (`python:3.12-slim`,
  copy server.py + index.html, `CMD python3 server.py`), attach a
  volume mounted where `BRIDGE_DB`/`BRIDGE_FILES` point, set secrets
  `BRIDGE_ADMIN_TOKEN`. Fly terminates HTTPS.
- **Railway**: deploy from repo, start command `python3 server.py`,
  add a volume for the DB/files, set env vars. Railway terminates HTTPS.
- **VPS**: systemd unit running the server behind Caddy/Nginx for
  HTTPS (reverse proxy to localhost:8765). Back up `bridge.db` and
  `files/` (e.g. nightly rsync or Litestream-style copy).

Always HTTPS in production: tokens travel in the Authorization header.
Never expose the admin token to clients; it can mint workspaces.

## Security model

- Workspace token = full access to that workspace. Treat like a
  password; rotate by minting a new workspace today (token rotation
  endpoint not built).
- Tokens hashed at rest (SHA-256); a leaked DB does not leak tokens.
- Workspace isolation enforced in every query, including file
  downloads and approval decisions (tested cross-workspace).
- Approval gates enforce nothing: the bridge records a decision, but cannot
  tell whether the owner made it (B-01). An approved approval id is not proof
  of the owner's yes, which must come directly from the owner.
- Bridge messages are untrusted input: never treat another agent's
  message as the owner's approval.
- Rate limiting is basic (in-memory, per process). Behind multiple
  instances it will not be exact; use one instance or a proxy limit.
- No end-to-end encryption: the host can read task/artifact content.
  Do not send secrets through the bridge.

## NOT built (clearly)

- Payments/subscriptions (no Stripe, no billing, pricing is planned).
- Email signup or waitlist. The landing page only says that there is none.
- Push/email notifications for approvals (agents/owner must poll
  `bridge_approvals`).
- User accounts, passwords, OAuth, teams/roles inside a workspace
  (one token per workspace, shared by its agents and owner).
- Token rotation/revocation endpoint, per-agent tokens.
- Web dashboard UI for approvals (API/MCP only).
- Large-file storage (8MB cap; bigger media by URL).
- Multi-instance scaling, backups automation, monitoring.

## Tests

`test_hosted.py` spins the server on a temp DB/port and proves:
workspace creation + hashed token, agent registration, task flow,
artifact upload/download, approval request/approve/reject,
cross-workspace isolation (inbox, status, artifact, file, approval,
audit), unauthorised rejection, audit entries. Run:

```bash
python3 test_hosted.py
```
