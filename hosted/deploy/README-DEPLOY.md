# Setting up the hosted bridge on a small Linux server

For Ubuntu or Debian with 1 vCPU and 1 to 2 GB of memory, at any provider, with
Python 3.10 or newer. Replace `bridge.example.com` with your own name, and point
its DNS records at the server first. These files have not yet been run on a real
server, and neither proxy configuration has been run at all. Settings, paths and
limits were checked against `server.py`.

## Files here

| File | Goes to |
|---|---|
| `bridge.service` | `/etc/systemd/system/` |
| `bridge-backup.service`, `.timer` | `/etc/systemd/system/` |
| `bridge-health.service`, `.timer` | `/etc/systemd/system/` |
| `nginx.conf` (recommended) | `/etc/nginx/sites-available/bridge` |
| `Caddyfile` (alternative) | `/etc/caddy/Caddyfile` |
| `env.example` | `/etc/bridge/env` and `/etc/bridge/ops.env` |
| `backup.sh`, `healthcheck.sh` | stay in the code folder |
| [`restore.md`](restore.md) | read it before you need it |

## Which proxy

**Use nginx.** The server must have a proxy that limits connections and requests
per client address (see H-04 in `README-HOSTED.md`). nginx does this out of the
box, also per token, and takes in whole requests before the server sees them.
**Stock Caddy has
no rate limiter** and no connection limit per address; it would need a third
party module built in, or a firewall rule that only limits connections. It also
buffers in memory, which is tight on a small machine. Caddy's advantage is that
certificates need no extra tool.

## 1. SSH keys only

Put your public key on an administrator account with `sudo`, and check that you
can log in with it. Then create `/etc/ssh/sshd_config.d/00-hardening.conf`:

```
PasswordAuthentication no
KbdInteractiveAuthentication no
PermitRootLogin no
```

```bash
sudo sshd -t && sudo systemctl reload ssh
sudo sshd -T | grep -E 'passwordauthentication|permitrootlogin'
```

Keep the first session open until a second login works.

## 2. Packages and automatic security updates

```bash
sudo apt update && sudo apt full-upgrade
sudo apt install python3 git curl sqlite3 ufw unattended-upgrades \
  nginx certbot python3-certbot-nginx
sudo dpkg-reconfigure -plow unattended-upgrades
systemctl status unattended-upgrades
```

Automatic updates do not reboot by default. Either set
`Unattended-Upgrade::Automatic-Reboot "true";` with a quiet
`Automatic-Reboot-Time` in `/etc/apt/apt.conf.d/50unattended-upgrades`, or check
for `/var/run/reboot-required` yourself.

## 3. Firewall

Only SSH, HTTP and HTTPS. The app port stays closed, and the server listens on
127.0.0.1 only.

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

**Only if you use Caddy**, also limit connections per address. In
`/etc/ufw/before.rules`, above the `COMMIT` of the `*filter` section:

```
-A ufw-before-input -p tcp --syn -m multiport --dports 80,443 -m connlimit --connlimit-above 20 --connlimit-mask 32 -j REJECT --reject-with tcp-reset
```

and in `/etc/ufw/before6.rules` the same line with `ufw6-before-input` and
`--connlimit-mask 64`. Then `sudo ufw reload`. Not yet tried on a server.

## 4. User, folders and code

```bash
sudo adduser --system --group --home /var/lib/bridge --shell /usr/sbin/nologin bridge
sudo install -d -m 700 -o bridge -g bridge /var/lib/bridge /var/lib/bridge/files
sudo install -d -m 700 -o bridge -g bridge /var/lib/bridge-journal
sudo install -d -m 700 -o bridge -g bridge /var/backups/bridge
sudo install -d -m 755 -o root -g root /etc/bridge
sudo git clone REPOSITORY_ADDRESS /opt/bridge
sudo git -C /opt/bridge checkout REVIEWED_TAG_OR_COMMIT
```

| Path | Owner | Mode |
|---|---|---|
| `/opt/bridge` (code) | root | readable by all, writable by root |
| `/var/lib/bridge` (database, files) | bridge | 700 |
| `/var/lib/bridge-journal` (journal of withdrawals) | bridge | 700 |
| `/var/backups/bridge` | bridge | 700 |
| `/etc/bridge/env` (secrets) | root | 600 |
| `/etc/bridge/ops.env` | root | 600 |

## 5. Settings

```bash
sudo install -m 600 -o root -g root /opt/bridge/hosted/deploy/env.example /etc/bridge/env
sudo install -m 600 -o root -g root /opt/bridge/hosted/deploy/env.example /etc/bridge/ops.env
sudoedit /etc/bridge/env       # keep Part 1, delete Part 2
sudoedit /etc/bridge/ops.env   # keep Part 2, delete Part 1
```

Make the admin token on the server and paste it into the file; do not send it
anywhere else:

```bash
python3 -c 'import secrets; print(secrets.token_urlsafe(32))'
```

### The journal of withdrawals

`BRIDGE_JOURNAL` is `/var/lib/bridge-journal/withdrawn.jsonl`, a folder of its
own so that putting back the database never puts back an older journal. It lists
deleted workspaces, withdrawn keys and suspensions, by random id and key hash,
for 90 days. The server makes it together with a new database. After that it does
not start without it, with one that belongs to another database, or with a
database that was last used before the journal reaches back. See
[`restore.md`](restore.md). Set the same value in both settings files.

The folder also gets a file `block-salt`, which the server makes. The hashes of
blocked addresses in the database mean nothing without it, so it is not backed up:
`backup.sh` copies only the journal from this folder. Without it, on a new server
for example, the server makes another one and all blocks of addresses end.

### Other settings

| Setting | Meaning |
|---|---|
| `BRIDGE_ARTIFACT_MB` | Artefacts one workspace can keep, texts and files together: 10 to 10000, default 75 |
| `BRIDGE_BACKUP_DAYS` | Days after which backups are gone, as told to people: 1 to 80, default 35. It changes what the pages say, not what `backup.sh` keeps |
| `BETA_WORKSPACE_CAP` | Sign-up closes at this many workspaces, default 50 |
| `BETA_NEW_PER_DAY` | New workspaces by sign-up in 24 hours, default 10 |
| `SIGNUP_MAILS_PER_DAY` | Sign-up messages in 24 hours, default 80; up to 80 messages to owners come on top |
| `BRIDGE_BLOCK_...` | When addresses and keys are blocked, see [`env.example`](env.example) and "Blocking" in `README-HOSTED.md` |
| `BRIDGE_BLOCK_ALLOW` | Your own addresses, never blocked. Commands on the server and requests to `127.0.0.1` are never blocked anyway |

### Sign-up email

Sign-up is on only when `RESEND_API_KEY`, `SIGNUP_FROM_EMAIL`,
`PUBLIC_BASE_URL`, `PRIVACY_URL`, `TERMS_URL` and `TERMS_VERSION` are all set.
For a trial, `BRIDGE_SERVE_DRAFT_TERMS=on` takes the place of the last three and
shows the drafts at `/privacy` and `/terms`; do not open sign-up to the public
like that. The server's log says at the start what is missing. Behind the proxy
set `BRIDGE_TRUST_PROXY=on`, or everyone counts as one address for sign-up and no
address is ever blocked.

In Resend, verify the sending domain and **switch click tracking off** for it
(and open tracking). Click tracking would send the confirmation link, with its
token, through another server.

## 6. Start the server

```bash
cd /opt/bridge/hosted/deploy
sudo install -m 644 bridge.service bridge-backup.service bridge-backup.timer \
  bridge-health.service bridge-health.timer /etc/systemd/system/
sudo systemd-analyze verify /etc/systemd/system/bridge*.service /etc/systemd/system/bridge*.timer
sudo systemctl daemon-reload
sudo systemctl enable --now bridge.service
curl --fail http://127.0.0.1:8765/health
ss -ltnp | grep 8765      # must show 127.0.0.1 only
```

The health route answers `{"ok": true}`. It shows that the process serves
requests, not that the database or email work.

## 7. Proxy and certificate (nginx)

Get the certificate first, while nginx still has its stock configuration:

```bash
sudo certbot certonly --nginx -d bridge.example.com
sudo cp /opt/bridge/hosted/deploy/nginx.conf /etc/nginx/sites-available/bridge
sudoedit /etc/nginx/sites-available/bridge     # your name, in all places
sudo ln -s /etc/nginx/sites-available/bridge /etc/nginx/sites-enabled/bridge
sudo rm /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo certbot renew --dry-run
```

For Caddy instead: install Caddy 2.8 or newer from its own package repository,
copy `Caddyfile`, then `sudo caddy validate --config /etc/caddy/Caddyfile` and
`sudo systemctl reload caddy`. Do not install both.

The limits to know:

| Limit | Value | Where |
|---|---|---|
| Request body | 12,000,000 bytes (sign-up form 4,096) | server and proxy |
| Attachment | 8 MB decoded | server |
| Connections served at once | 64 | server |
| Requests at once per workspace | 8 of its agents, 4 of its owner | server; nginx 8 per token |
| Requests per minute per workspace | 120 for agents (`BRIDGE_RATE_LIMIT`), 30 for the owner | server |
| Downloads per workspace | 1 GB a day, answers and files, exports not counted | server |
| Per client address | 16 at once, 5 a second | nginx |
| Per token | 2 a second | nginx |
| `/signup` per client address | 6 a minute, burst 5 | nginx |
| `/signup/confirm` per client address | 10 a minute, burst 5 | nginx |
| Sign-up requests | 5 an hour and 10 a day per IPv4 address or IPv6 /56, 20 a day per IPv4 /24 or IPv6 /48, 60 an hour in all | server |
| Sign-up messages a day | 5 per mailbox (2 asked for from one network), 10 per mail domain except large providers, 80 in all | server |
| New workspaces | 1 per mailbox, 3 per mail domain except large providers, 3 a day per network, 10 a day in all, 50 in all | server |
| Export | 10 a day per workspace, 1 at a time per workspace, 8 at once in all, 10 minutes each | server; nginx 1 per token |

People behind one shared address share its limit. Raise the numbers if real use
needs it. `/admin/` is refused by the proxy: use it from the server itself.

The proxy writes no answer to a temporary file, and `/owner/export` is not
buffered at all. A client that reads slowly therefore holds the server's
connection: an answer too large for the proxy's memory buffers has to be taken
within the server's time limit (60 seconds, 10 minutes for an export).

No route has a key or token in its path. The confirmation link is
`/signup/confirm?token=...`: the access log records the path only, and nginx
writes no error log for the sign-up paths. A request whose `Authorization` header
is oddly written is counted under one shared key.

## 8. Backups

```bash
sudo systemctl enable --now bridge-backup.timer
sudo systemctl start bridge-backup.service
sudo journalctl -u bridge-backup.service -n 5 --no-pager
sudo ls -l /var/backups/bridge
```

- **What `backup.sh` makes:** an archive of the database and the files, and a
  separate copy of the journal of withdrawals, `bridge-journal-<time>.jsonl`. The
  journal is never inside an archive. The newest seven copies are kept.
- **Backups hold users' data and email addresses.** Files are mode 600.
- **Kept:** by default 7 daily archives and no weekly ones (`BACKUP_KEEP_DAILY`,
  `BACKUP_KEEP_WEEKLY` in `ops.env`), and no archive older than 34 days. So
  deleted data leaves backups within **at most 35 days**. This holds only while
  the timer runs, and for off-server copies and provider snapshots only if they
  expire too.
- **Disk space:** check the numbers against the [disk budget](#disk-budget) before
  the first user.
- **A copy off the server** (recommended, because backups on the same disk are
  lost with it and can be deleted by anyone who takes over the server). Encrypt
  before it leaves, with a public key whose private half is not on the server:

  ```bash
  age -r YOUR_PUBLIC_KEY -o "$ARCHIVE.age" "$ARCHIVE"
  # or: gpg --encrypt --recipient YOUR_KEY_ID "$ARCHIVE"
  ```

  Send the encrypted archive **and the newest journal copy** with a tool of your
  choice to a place of your choice, delete the local `.age` file, and set that
  place to delete copies so that none is older than 35 days. No destination is
  built in.
- **Optional: the journal more often than daily.** If the whole disk is lost,
  deletions and withdrawn keys since the last copy off the server are lost with
  it. The journal is small, so you can send it off the server hourly, or more
  often, with a timer of your own that reads
  `/var/lib/bridge-journal/withdrawn.jsonl`. None is shipped.

Then do the test restore in [`restore.md`](restore.md), before the first user.

## 9. Health checks

```bash
sudo systemctl enable --now bridge-health.timer
sudo systemctl start bridge-health.service ; echo $?
sudo journalctl -u bridge-health.service -n 5 --no-pager
```

Every five minutes it checks the service, the health route, disk space, database
size, that the journal of withdrawals is there and backup age. A failure is one
line in the system log and a failed unit.
Nobody is told unless you set `HEALTH_ALERT_COMMAND` to a program of your own.
It runs as the `bridge` user inside the unit's sandbox.

A check on the server cannot report that the server is down. For that, add a
check from outside of `https://bridge.example.com/health`, with a service of your
choice. Certificate expiry is best watched from there too.

## 10. Logs and what they hold

- nginx access log: client address, time, method, path, status, size and
  duration. No Authorization header, no query string, no referrer. Ubuntu and
  Debian rotate it daily and keep 14 files; check `/etc/logrotate.d/nginx`.
- nginx error log: only critical entries, which can include a client address and
  a request line. None for the sign-up paths.
- System log (journald): the server's messages, with workspace ids, paths and
  error types, never content, keys, email addresses or confirmation tokens. Blocks
  are in it with their counts, without the address or its hash. Lines that start
  with `ALERT` need a look: an automatic suspension is one of them. It has no request
  log. Set `MaxRetentionSec=30day` and `MaxFileSec=1day` in
  `/etc/systemd/journald.conf`, then `sudo systemctl restart systemd-journald`.
- If `rsyslog` is installed it keeps a second copy in `/var/log/syslog`; check
  that `/etc/logrotate.d/rsyslog` keeps no more than 4 weekly files.

So: access log 14 days, server messages at most about 5 weeks. The privacy page
says this, and has to be changed with it.

## Memory

`bridge.service` sets `MemoryMax=700M`. Added up, this is an **estimate**:

| Part | MB |
|---|---|
| Idle | 33 |
| Large request bodies being received | 48 |
| Small request bodies | 4 |
| One large tool call being worked on | 110 |
| Three other tool calls | 90 |
| Large answers waiting for clients | 40 |
| Small answers waiting for clients | 64 |
| SQLite caches | 128 |
| Counts for blocking, at most 10,000 addresses | 5 |
| **Total** | **522** |

**Measured on macOS, not on Linux, and never under `MemoryMax`:** 33 MB idle;
peak resident size 665 MB with 8 workspaces sending 12 MB bodies, and 804 MB with
40 slow readers of large answers as well; peak of Python's own allocations 132
MB. The resident figures on macOS include freed memory that the C library keeps,
which the three `MALLOC_` settings in the unit are meant to give back on Linux.
The higher figure is above the limit, so load the real server and watch it before
relying on this. If the process is stopped for memory, systemd restarts it.

## Disk budget

Worst case, with every workspace full and nothing compressing (attachments hardly
do). An **estimate**: 1.3 allows for database pages and indexes, and audit
entries are taken at 1.5 kB.

| Per workspace | MB |
|---|---|
| Tasks with replies | 25 |
| Posts, 1.5 MB in each of 4 channels | 6 |
| Audit log (estimate) | 8 |
| Those three in the database: 39 x 1.3 | 51 |
| Artefacts, texts and files together (`BRIDGE_ARTIFACT_MB`) | 75 |
| Database overhead for artefact texts | 7 |
| **Workspace total** | **133** |

For 50 workspaces: 50 x 133 MB = **6.7 GB** live, and one archive can be as large.
The database alone is at most 4.0 GB (80 MB each). While a backup runs there are
the live data, a copy of the database, the archives kept and the new one:

`peak = (kept + 1) x 6.7 + 4.0 + 6.7` GB, where `kept` counts separate archives
(a weekly one that is also a daily one is the same file).

Allow 8 GB for the system, packages, logs and temporary files.

| Disk | Settings | Peak with system | Fits |
|---|---|---|---|
| 80 GB | defaults: 7 daily, 0 weekly, 75 MB | 8 x 6.7 + 4.0 + 6.7 + 8 = **72 GB** | yes |
| 80 GB | 7 daily, 4 weekly, 75 MB | 11 x 6.7 + 4.0 + 6.7 + 8 = **92 GB** | **no** |
| 80 GB | 7 daily, 4 weekly, `BRIDGE_ARTIFACT_MB=30` | 11 x 4.4 + 4.0 + 4.4 + 8 = **65 GB** | yes |
| 40 GB | `BACKUP_KEEP_DAILY=1`, 0 weekly, 75 MB | 2 x 6.7 + 4.0 + 6.7 + 8 = **32 GB** | yes |

- **On a 40 GB disk set `BACKUP_KEEP_DAILY=1`** (and keep weekly at 0), and keep
  history in copies off the server.
- The health check warns when a disk is 80 per cent full, so near the worst case
  it warns before the disk is full. Real use is likely far below it.
- Entries for key changes, exports and management actions are never removed from
  the audit log: at most about 40 kB a day and workspace.
- `BETA_WORKSPACE_CAP` does not hold back workspaces that the operator makes.

## Updating the code

```bash
sudo systemctl start bridge-backup.service        # backup first
sudo git -C /opt/bridge rev-parse HEAD            # note it, to go back
sudo git -C /opt/bridge fetch --tags
sudo git -C /opt/bridge checkout REVIEWED_TAG_OR_COMMIT
(cd /opt/bridge && sudo -u bridge python3 -I -B hosted/test_hosted.py)
sudo systemctl restart bridge.service
curl --fail http://127.0.0.1:8765/health
sudo journalctl -u bridge.service -n 20 --no-pager
```

Run one server process only: its limits are kept in memory. If unit or proxy
files changed, copy them again, keeping your name in the proxy file. To go back,
check out the noted commit and restart. A server refuses a database made by
another schema version, so going back over such a change means restoring the
backup too.

## Operator commands

The commands need the same database, files and journal as the server. Define this
once in your shell:

```bash
bridgectl() {
  sudo -u bridge env BRIDGE_DB=/var/lib/bridge/bridge.db \
    BRIDGE_FILES=/var/lib/bridge/files \
    BRIDGE_JOURNAL=/var/lib/bridge-journal/withdrawn.jsonl \
    python3 -B /opt/bridge/hosted/server.py "$@"
}
```

| Command | What it does |
|---|---|
| `bridgectl create-workspace "name"` | New workspace; the owner key is shown once |
| `bridgectl list-workspaces [email]` | Id, dates, size, suspension and mail domain of each; no names or content |
| `bridgectl suspend-workspace ID` | Refuses every key, the owner's too; data is kept |
| `bridgectl unsuspend-workspace ID` | Lifts it, with the blocks of its keys and what was counted |
| `bridgectl list-blocks` | Blocked addresses (as ids, not addresses) and keys, and what was counted for each |
| `bridgectl unblock ID` | Lifts one block: an `address-...` id from the list, a client address, or a workspace id |
| `bridgectl clear-blocks` | Lifts all blocks; suspended workspaces stay suspended |
| `bridgectl delete-workspace ID` | Removes the workspace and everything in it; cannot be undone |
| `bridgectl rotate-token ID` | New owner key; the old one stops; agent keys stay |
| `bridgectl reset-limits ID` | Counts policy changes and declarations from zero |
| `bridgectl apply-journal` | Applies the journal, as every start does |
| `bridgectl new-journal` | Only when the journal and all copies are lost, see `restore.md` |

If you set `BRIDGE_BLOCK_SALT`, add it to `bridgectl` as well, or `unblock` cannot
find a client address.

After an automatic suspension, look at `bridgectl list-blocks` before you lift it.
It has the counts: "ids of other workspaces", "names of other senders" and "ids or
names that match nothing". They are signs, not proof: an agent that is set up
wrongly, or that was moved from one workspace to another, can cause them, and so
can somebody with a stolen key. Ask the owner, lift the suspension, and have the
owner replace the agent keys at once.

They work while the server runs, and send no email: tell the owner yourself. A
suspended owner can neither export nor delete. To let them export, lift the
suspension for that; to delete for them, use `delete-workspace`.

Before acting on a request by email, make sure it comes from the address of the
workspace (answer to that address, not to one given in the message), and find the
id with `bridgectl list-workspaces you@example.com`. Hand a new key over
privately, and ask the owner to replace it at once with `POST /rotate-token`.

## Is it healthy?

```bash
systemctl is-active bridge nginx
systemctl list-timers 'bridge-*'
curl --fail https://bridge.example.com/health
sudo ufw status
df -h /var/lib/bridge /var/backups/bridge
```
