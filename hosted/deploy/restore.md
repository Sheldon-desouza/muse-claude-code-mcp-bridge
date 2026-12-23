# Restoring the hosted bridge

These steps have not yet been run on a real server. Do the drill below before the
first user.

## What is backed up

| | Where on the server | In a backup |
|---|---|---|
| Database | `/var/lib/bridge/bridge.db` | `bridge-daily-<time>.tar.gz` (or `bridge-weekly-`) |
| Attached files | `/var/lib/bridge/files/` | the same archive |
| Journal of withdrawals | `/var/lib/bridge-journal/withdrawn.jsonl` | `bridge-journal-<time>.jsonl`, never in the archive |

Restore the database and the files together, from the same archive: at its start
the server deletes files that no database record names.

Archives hold users' data and email addresses. Do not copy them to a laptop or
any other place that is not meant for them.

## The journal of withdrawals

A restore goes back in time. Without more, deleted workspaces would return, and
revoked or replaced keys would work again. So the server also writes each
deletion, revocation, key replacement, suspension and unsuspension to a journal
outside the database, before it saves the change. A line holds a time, the random
id of the workspace and, for keys, SHA-256 hashes of random keys. No names, no
addresses, no content. Lines older than 90 days are taken out.

**Keep the live journal. Never put an older copy over it.** A restore replaces
the database and the files, and leaves `/var/lib/bridge-journal` as it is. At its
start the server applies the journal to the restored database.

The server, and every command, refuses to run when:

| Message says | Meaning | What to do |
|---|---|---|
| the journal of withdrawals is not at ... | it is missing | [put back the newest copy](#if-the-journal-is-lost-too) |
| ... belongs to another database | wrong journal for this database | put back the right one |
| this database was last used before ... | the backup is older than the journal reaches back | use a newer backup |
| ... is not a journal of withdrawals, or its beginning is damaged | damaged file | put back the newest copy |
| line N of the journal ... is damaged, or one before it is missing | damaged or changed file | put back the newest copy. Only if there is none, `new-journal`: it puts the file aside and goes on with the lines before the damage |
| line N ... was written by a newer version | older code than before | go back to the newer code |

## The command used below

Every command needs the same three paths as the server. Define this once in your
shell:

```bash
bridgectl() {
  sudo -u bridge env BRIDGE_DB=/var/lib/bridge/bridge.db \
    BRIDGE_FILES=/var/lib/bridge/files \
    BRIDGE_JOURNAL=/var/lib/bridge-journal/withdrawn.jsonl \
    python3 -B /opt/bridge/hosted/server.py "$@"
}
```

## Restore on the server

```bash
# 1. Stop the server and the timers.
sudo systemctl stop bridge-health.timer bridge-backup.timer bridge.service

# 2. The live journal must be there. If this fails, see the section after the next.
sudo test -s /var/lib/bridge-journal/withdrawn.jsonl && echo journal is there

# 3. Pick an archive (times are UTC).
sudo ls -l /var/backups/bridge
ARCHIVE=/var/backups/bridge/bridge-daily-REPLACE.tar.gz

# 4. Unpack into a new directory and check the database.
sudo install -d -m 700 -o bridge -g bridge /var/lib/bridge-restore
sudo -u bridge tar -xzf "$ARCHIVE" -C /var/lib/bridge-restore
sudo -u bridge sqlite3 /var/lib/bridge-restore/bridge.db 'PRAGMA integrity_check;'
```

The last command must print `ok`. If not, take another archive.

```bash
# 5. Keep the damaged data aside, put the restored data in place.
#    /var/lib/bridge-journal is not touched.
sudo mv /var/lib/bridge /var/lib/bridge-damaged
sudo mv /var/lib/bridge-restore /var/lib/bridge
sudo chmod 700 /var/lib/bridge
sudo chmod 600 /var/lib/bridge/bridge.db

# 6. Apply the journal and read what it did, before anything is served.
bridgectl apply-journal

# 7. Start and check.
sudo systemctl start bridge.service bridge-health.timer bridge-backup.timer
curl --fail http://127.0.0.1:8765/health
sudo journalctl -u bridge.service -n 20 --no-pager
```

Step 6 prints what was applied, such as deleted workspaces or withdrawn keys, and
logs a line "journal of withdrawals applied". Each start also logs how many entries
the journal has and the time of the last one. **Compare that with the last deletion
or withdrawal you know of:** a line that is missing in the middle is noticed, a
line that is missing at the end is not. An empty list means that nothing
had been withdrawn since the backup. The server applies the journal at every
start too, so step 6 is a chance to look first. If it prints `folders_left` above
0, some files of deleted workspaces could not be removed; find out why.

The old `bridge.db-wal` and `bridge.db-shm` stay with the damaged data. Never
place them next to a restored database. Once the restore is confirmed, delete
`/var/lib/bridge-damaged` within a few days: nothing else expires it.

### What a restore still loses

- Everything written since the backup: tasks, replies, files, settings.
- Workspaces and agent keys made since the backup are not there. Tell those users.
- A key that was replaced since the backup stays replaced, and its successor
  works, unless its workspace or agent was itself made after the backup.
- Keys that were revoked stay revoked, and suspended workspaces stay suspended, in
  the same way: automatically, by you, or with a legal hold. The owner of an
  automatically suspended one still has to withdraw the same keys to lift it.
- **Blocks are not kept.** Blocked addresses, blocked keys and the number of blocks
  go back to what they were at the time of the backup, because they are not in the
  journal. Somebody who was blocked since can try again and begins at an earlier
  step. Look at `bridgectl list-blocks`, and suspend a workspace yourself if one of
  its keys was being misused.
- The downloads of the day and all counts per minute, hour and address start again,
  as after any restart. Messages to owners that waited for the mail service are lost.

## If the journal is lost too

Each backup run copies the journal to `/var/backups/bridge`, and the newest seven
copies are kept. Use the **newest** one you have, from the server or from off the
server:

```bash
sudo ls -l /var/backups/bridge/bridge-journal-*.jsonl
sudo install -d -m 700 -o bridge -g bridge /var/lib/bridge-journal
sudo install -m 600 -o bridge -g bridge \
  /var/backups/bridge/bridge-journal-REPLACE.jsonl /var/lib/bridge-journal/withdrawn.jsonl
```

Then carry on with the restore. **What was withdrawn after that copy was made is
lost**: tell users that data deleted and keys withdrawn since that time may work
again, and ask them to do it once more. Suspend again what you had suspended.

Only if there is no copy at all:

```bash
bridgectl new-journal
```

This begins an empty journal and accepts the database as it is. If the file is
there but damaged, it is put aside as `withdrawn.jsonl.damaged-...`, and the lines
before the damage are kept. Everything
deleted or withdrawn since the backup is back, and no list of it exists. Tell all
users, ask them to delete and revoke again, and use `rotate-token` for any owner
key known to have leaked. Take a backup straight afterwards. Never use
`new-journal` to get past a refusal while a journal or a copy exists: it skips
the checks.

## Test-restore drill (monthly, and after any change to the schema)

This uses a scratch directory and a second port. The live server keeps running.
**The drill must use a copy of the journal**: a command or server pointed at the
live one would write to it.

```bash
sudo install -d -m 700 -o bridge -g bridge /var/lib/bridge-drill
ARCHIVE="$(sudo find /var/backups/bridge -name 'bridge-daily-*.tar.gz' | sort | tail -n 1)"
sudo -u bridge tar -xzf "$ARCHIVE" -C /var/lib/bridge-drill
sudo -u bridge cp /var/lib/bridge-journal/withdrawn.jsonl /var/lib/bridge-drill/withdrawn.jsonl
sudo -u bridge sqlite3 /var/lib/bridge-drill/bridge.db 'PRAGMA integrity_check;'

# Apply the copy of the journal to the copy of the database.
sudo -u bridge env BRIDGE_DB=/var/lib/bridge-drill/bridge.db \
  BRIDGE_FILES=/var/lib/bridge-drill/files \
  BRIDGE_JOURNAL=/var/lib/bridge-drill/withdrawn.jsonl \
  python3 -B /opt/bridge/hosted/server.py apply-journal
sudo -u bridge sqlite3 /var/lib/bridge-drill/bridge.db 'SELECT count(*) FROM workspaces;'

# Start a second server on the copy. It gets a throwaway admin token and no
# email settings, so it cannot send anything. Stop it with Ctrl+C.
sudo -u bridge env -i \
  BRIDGE_DB=/var/lib/bridge-drill/bridge.db \
  BRIDGE_FILES=/var/lib/bridge-drill/files \
  BRIDGE_JOURNAL=/var/lib/bridge-drill/withdrawn.jsonl \
  BRIDGE_ADMIN_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')" \
  PORT=8799 \
  python3 -B /opt/bridge/hosted/server.py
```

In a second shell: `curl --fail http://127.0.0.1:8799/health`. Then stop the
server and remove the copy:

```bash
sudo rm -rf /var/lib/bridge-drill
```

Note the date, the archive used and the result.

## Restoring from an off-server copy

Decrypt it first, on the server, with the private key that you keep elsewhere,
for example `age -d -i KEYFILE -o bridge-daily-REPLACE.tar.gz bridge-daily-REPLACE.tar.gz.age`,
then continue with the restore. If the server itself is new, set it up as in
`README-DEPLOY.md`, keep the service stopped, and put back the newest journal
copy as above before step 5. Remove the key file from the server afterwards.
