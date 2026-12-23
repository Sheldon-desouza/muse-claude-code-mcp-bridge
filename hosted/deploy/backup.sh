#!/usr/bin/env bash
# Back up the bridge: a consistent copy of the live database plus the attached
# files, in one compressed archive. The journal of withdrawals (deleted
# workspaces and withdrawn keys, no personal data) is copied to a file of its own
# and is never in the archive: a restore must not put back an older one.
#
# THE ARCHIVES HOLD USERS' DATA, INCLUDING EMAIL ADDRESSES. They are readable by
# their owner only. Kept: 7 daily and no weekly unless BACKUP_KEEP_DAILY or
# BACKUP_KEEP_WEEKLY say otherwise (the disk budget in README-DEPLOY.md), and no
# archive older than 34 days, so with a daily run no data stays in a backup on
# this server for more than 35 days. Copies taken off the server need the same
# expiry.
set -euo pipefail
umask 077

DB="${BRIDGE_DB:-/var/lib/bridge/bridge.db}"
FILES="${BRIDGE_FILES:-/var/lib/bridge/files}"
JOURNAL="${BRIDGE_JOURNAL:-/var/lib/bridge-journal/withdrawn.jsonl}"
DEST="${BACKUP_DIR:-/var/backups/bridge}"
KEEP_DAILY="${BACKUP_KEEP_DAILY:-7}"
KEEP_WEEKLY="${BACKUP_KEEP_WEEKLY:-0}"
MAX_AGE_MINUTES=$((34 * 24 * 60))

fail() { printf 'bridge-backup: FAILED: %s\n' "$1" >&2; exit 1; }

# More than 4 weekly ones would be cut off by the age limit anyway.
[[ "$KEEP_DAILY" =~ ^[1-7]$ ]] || fail "BACKUP_KEEP_DAILY must be 1 to 7"
[[ "$KEEP_WEEKLY" =~ ^[0-4]$ ]] || fail "BACKUP_KEEP_WEEKLY must be 0 to 4"
[ -f "$DB" ] || fail "no database at the path in BRIDGE_DB"
[ -s "$JOURNAL" ] || fail "no journal at the path in BRIDGE_JOURNAL"
[ "$(basename -- "$FILES")" = "files" ] || fail "BRIDGE_FILES must end in /files"
mkdir -p -- "$DEST"
chmod 700 "$DEST"

exec 9>"$DEST/.lock"
flock -n 9 || fail "another backup is running"

# Keep the newest $2 archives of kind $1. The names sort by time.
keep_newest() {
    local kind="$1" keep="$2" i
    local found=("$DEST/bridge-$kind-"*.tar.gz)
    [ -e "${found[0]}" ] || return 0
    for ((i = 0; i < ${#found[@]} - keep; i++)); do rm -f -- "${found[i]}"; done
}

# The journal first, so that it is copied even if the backup below fails. Each
# copy holds all lines of the last 90 days, so only the newest one matters; the
# others are there in case that one is damaged. A line cut off at the end, if
# one was being written, is known to the server.
journal_copy="$DEST/bridge-journal-$(date -u +%Y%m%dT%H%M%SZ).jsonl"
cp -- "$JOURNAL" "$journal_copy.partial" || fail "copy of the journal"
[ -s "$journal_copy.partial" ] || fail "the copy of the journal is empty"
chmod 600 "$journal_copy.partial"
mv -- "$journal_copy.partial" "$journal_copy"
journals=("$DEST/bridge-journal-"*.jsonl)
for ((i = 0; i < ${#journals[@]} - 7; i++)); do rm -f -- "${journals[i]}"; done

# Expire first, so that the age limit holds even if the backup below fails.
find "$DEST" -maxdepth 1 -type f \( -name 'bridge-*.tar.gz' -o -name '*.partial' \) \
    -mmin +"$MAX_AGE_MINUTES" -delete
# Left over from a run that was killed.
find "$DEST" -maxdepth 1 -type d -name '.stage.*' -mmin +60 -exec rm -rf -- {} +

stage="$(mktemp -d "$DEST/.stage.XXXXXXXX")"
partial=""
cleanup() {
    rm -rf -- "$stage"
    if [ -n "$partial" ]; then rm -f -- "$partial"; fi
}
trap cleanup EXIT

# SQLite's online backup, never a plain copy of a live file, then a check of the
# copy. mode=rw: do not create a database that is not there.
python3 -I - "$DB" "$stage/bridge.db" <<'PY' || fail "database copy or integrity check"
import pathlib, sqlite3, sys
source = sqlite3.connect(pathlib.Path(sys.argv[1]).resolve().as_uri() + "?mode=rw", uri=True, timeout=30)
copy = sqlite3.connect(sys.argv[2])
source.backup(copy)
source.close()
copy.execute("PRAGMA journal_mode=DELETE")
result = [row[0] for row in copy.execute("PRAGMA integrity_check")]
copy.close()
if result != ["ok"]:
    sys.exit("integrity check failed")
PY

# The database first, the files after it: a file added in between is removed by
# the server's sweep at its next start.
members=(-C "$stage" bridge.db)
if [ -d "$FILES" ]; then
    members+=(-C "$(dirname -- "$FILES")" files)
else
    mkdir "$stage/files"
    members+=(files)
fi

stamp="$(date -u +%Y%m%dT%H%M%SZ)"
name="$DEST/bridge-daily-$stamp.tar.gz"
partial="$name.partial"
status=0
tar -czf "$partial" "${members[@]}" || status=$?
# GNU tar gives 1 when a file changed or went away while it was read, which a
# running server can cause. Anything above that is a real failure.
[ "$status" -le 1 ] || fail "archive (tar status $status)"
tar -tzf "$partial" >/dev/null || fail "archive cannot be read back"
chmod 600 "$partial"
mv -- "$partial" "$name"
partial=""

# A weekly copy (a hard link, no extra space) when the last is 7 days old.
recent="$(find "$DEST" -maxdepth 1 -type f -name 'bridge-weekly-*.tar.gz' -mmin -$((7 * 24 * 60 - 120)))"
if [ -z "$recent" ] && [ "$KEEP_WEEKLY" -gt 0 ]; then
    ln -- "$name" "$DEST/bridge-weekly-$stamp.tar.gz"
fi

keep_newest daily "$KEEP_DAILY"
keep_newest weekly "$KEEP_WEEKLY"
printf 'bridge-backup: ok %s\n' "$(basename -- "$name")"
