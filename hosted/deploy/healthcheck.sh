#!/usr/bin/env bash
# Local health check: service and its restarts, health route, disk space, database
# size, the journal of withdrawals and age of the newest backup. Silent when all
# is well. Otherwise one log line and exit 1. It contacts nothing outside this machine; HEALTH_ALERT_COMMAND, if set
# to a program, is run with the message as its only argument.
set -euo pipefail

DB="${BRIDGE_DB:-/var/lib/bridge/bridge.db}"
JOURNAL="${BRIDGE_JOURNAL:-/var/lib/bridge-journal/withdrawn.jsonl}"
DEST="${BACKUP_DIR:-/var/backups/bridge}"
PORT="${PORT:-8765}"
SERVICE="${HEALTH_SERVICE:-bridge.service}"
DISK_PERCENT="${HEALTH_DISK_PERCENT:-80}"
DB_MAX_MB="${HEALTH_DB_MAX_MB:-5000}"
BACKUP_MAX_HOURS="${HEALTH_BACKUP_MAX_HOURS:-26}"
# A restart by itself is reported for this many minutes. Longer than the timer's five.
RESTART_MINUTES="${HEALTH_RESTART_MINUTES:-11}"
UPTIME_FILE="${HEALTH_UPTIME_FILE:-/proc/uptime}"
ALERT="${HEALTH_ALERT_COMMAND:-}"

problems=()

systemctl is-active --quiet "$SERVICE" || problems+=("service is not active")

# systemd starts the service again after a crash or when it was stopped for
# memory, so that it is active says little. This finds a restart of the last minutes.
restarts="$(systemctl show -p NRestarts --value "$SERVICE" 2>/dev/null)" || restarts=""
since="$(systemctl show -p ActiveEnterTimestampMonotonic --value "$SERVICE" 2>/dev/null)" || since=""
up="$(cut -d. -f1 "$UPTIME_FILE" 2>/dev/null)" || up=""
if [[ "$restarts" =~ ^[1-9][0-9]*$ && "$since" =~ ^[0-9]+$ && "$up" =~ ^[0-9]+$ ]] &&
    [ $((up - since / 1000000)) -lt $((RESTART_MINUTES * 60)) ]; then
    problems+=("service was restarted by itself, $restarts times since it was last started by hand, the last time in the last $RESTART_MINUTES minutes")
fi

answer="$(curl --silent --fail --max-time 10 --noproxy '*' "http://127.0.0.1:$PORT/health")" || answer=""
case "$answer" in
    *'"ok"'*true*) ;;
    *) problems+=("health route does not answer") ;;
esac

for dir in "$(dirname -- "$DB")" "$DEST"; do
    used="$(df -P -- "$dir" 2>/dev/null | awk 'NR==2 { sub("%", "", $5); print $5 }')" || used=""
    if [ -z "$used" ]; then
        problems+=("cannot read disk use of $dir")
    elif [ "$used" -ge "$DISK_PERCENT" ]; then
        problems+=("disk of $dir is $used% full")
    fi
done

if [ -f "$DB" ]; then
    bytes=0
    for part in "$DB" "$DB-wal"; do
        if [ -f "$part" ]; then bytes=$((bytes + $(wc -c <"$part"))); fi
    done
    mb=$((bytes / 1048576))
    if [ "$mb" -gt "$DB_MAX_MB" ]; then problems+=("database is $mb MB"); fi
else
    problems+=("database file is missing")
fi

# Without it the server does not start again, and refuses every withdrawal.
[ -s "$JOURNAL" ] || problems+=("journal of withdrawals is missing or empty")

fresh="$(find "$DEST" -maxdepth 1 -type f -name 'bridge-daily-*.tar.gz' \
    -mmin -$((BACKUP_MAX_HOURS * 60)) 2>/dev/null)" || fresh=""
[ -n "$fresh" ] || problems+=("no backup in the last $BACKUP_MAX_HOURS hours")

[ "${#problems[@]}" -gt 0 ] || exit 0

message="bridge-health: FAILED: $(printf '%s; ' "${problems[@]}")"
message="${message%; }"
printf '%s\n' "$message" >&2
if [ -n "$ALERT" ]; then
    "$ALERT" "$message" || printf 'bridge-health: alert command failed\n' >&2
fi
exit 1
