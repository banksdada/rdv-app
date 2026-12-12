#!/usr/bin/env bash
# Scheduled database backup (global_test.md item 9).
#
# Postgres (production): pg_dump | gzip -> $BACKUP_DIR, then off-server copy
# via rclone when BACKUP_REMOTE (remote:path) is set, e.g. "b2:rdv-backups".
# SQLite (local dev): python sqlite3 dump, same output shape.
#
# Coolify: add a Scheduled Task on the api service:  0 2 * * *  /app/scripts/backup.sh
# (api image needs pg_dump for Postgres — the postgres:16-alpine tools are copied
#  in via the Dockerfile. Without it, run the schedule on the db service instead.)
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-./backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-14}"
mkdir -p "$BACKUP_DIR"
stamp="$(date +%Y%m%d-%H%M%S)"
out="$BACKUP_DIR/rdv-$stamp.sql.gz"

case "${DATABASE_URL:-}" in
  postgresql*|postgres*)
    pg_dump "$DATABASE_URL" | gzip > "$out"
    ;;
  sqlite:///./*|sqlite:///*)
    db_path="${DATABASE_URL#sqlite:///}"
    python3 - "$db_path" "$out" <<'PY'
import gzip, sqlite3, sys
src, out = sys.argv[1], sys.argv[2]
con = sqlite3.connect(src)
with gzip.open(out, "wt") as f:
    for line in con.iterdump():
        f.write(line + "\n")
PY
    ;;
  *)
    echo "backup.sh: DATABASE_URL unset or unsupported scheme: ${DATABASE_URL:-<empty>}" >&2
    exit 1
    ;;
esac

echo "backup written: $out ($(du -h "$out" | cut -f1))"

if [ -n "${BACKUP_REMOTE:-}" ]; then
  if command -v rclone >/dev/null 2>&1; then
    rclone copy "$out" "$BACKUP_REMOTE/"
    echo "off-server copy complete: $BACKUP_REMOTE/"
  else
    echo "WARNING: BACKUP_REMOTE set but rclone is not installed; backup is LOCAL ONLY." >&2
  fi
else
  echo "WARNING: BACKUP_REMOTE unset — backup exists only on this server." >&2
fi

# Retention: drop local dumps older than RETENTION_DAYS.
find "$BACKUP_DIR" -name 'rdv-*.sql.gz' -mtime +"$RETENTION_DAYS" -delete
