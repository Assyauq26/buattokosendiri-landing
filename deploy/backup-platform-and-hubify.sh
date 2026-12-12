#!/usr/bin/env bash
# Authenticated encrypted daily backup. Legacy snapshots remain untouched.
set -Eeuo pipefail
set +x
umask 077
[[ $EUID == 0 ]] || exit 1
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
[[ -f "$source_dir/backup-production-encrypted.py" ]] || { echo 'Reviewed encrypted backup operator missing'; exit 1; }
exec python3 "$source_dir/backup-production-encrypted.py"
