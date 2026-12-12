#!/usr/bin/env bash
# Authenticated encrypted daily backup. Legacy snapshots remain untouched.
set -Eeuo pipefail
set +x
umask 077
[[ $EUID == 0 ]] || exit 1
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ -f "$source_dir/backup-production-encrypted.py" ]] || { echo 'Reviewed encrypted backup operator missing'; exit 1; }
exec python3 "$source_dir/backup-production-encrypted.py"
# Historical implementation retained below for source audit only; never executed.
python3 "$source_dir/verify-target.py"
exec 8>/run/btos-platform-deploy.lock
flock -n 8
exec 9>/run/single-store-operation.lock
flock -n 9
[[ $(df -Pk /var | awk 'NR==2 {print $4}') -gt 3000000 ]] || { echo 'Insufficient backup space'; exit 1; }
root=/var/backups/btos-production
install -d -m 0700 "$root"
backup="$root/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 0700 "$backup"
docker exec btos-platform-db-1 pg_dump -U platform_owner -d platform -Fc > "$backup/platform.dump"
docker exec single-store-db-1 pg_dump -U postgres -d store -Fc > "$backup/hubify.dump"
for database in platform hubify; do
  test -s "$backup/$database.dump"
  docker exec -i btos-platform-db-1 pg_restore --list < "$backup/$database.dump" > "$backup/$database-index.txt"
done
tar -czf "$backup/config.tgz" -C / etc/btos-platform etc/btos-platform-target.json etc/single-store opt/single-store/deploy
tar -czf "$backup/hubify-media.tgz" -C /var/lib/single-store media
if [[ -d /var/backups/btos-legacy-recovery ]]; then
  tar -czf "$backup/legacy-recovery.tgz" -C /var/backups btos-legacy-recovery
fi
docker run --rm --network none -v single-store_caddy_data:/data:ro -v single-store_caddy_config:/config:ro -v "$backup:/backup" --entrypoint tar caddy:2-alpine -czf /backup/caddy-storage.tgz -C / data config
(cd "$backup"; sha256sum *.tgz *.dump > SHA256SUMS; sha256sum -c SHA256SUMS)
printf '%s\n' "$backup" > "$root/latest"
echo "Private backup verified: $backup"
