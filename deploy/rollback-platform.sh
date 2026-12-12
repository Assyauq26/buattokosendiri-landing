#!/usr/bin/env bash
set -Eeuo pipefail
set +x
umask 077
[[ $EUID -eq 0 ]] || exit 1
operator_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
python3 "$operator_dir/verify-target.py"
backup=${1:-}
[[ $backup =~ ^/var/backups/btos-platform/[0-9]{8}T[0-9]{6}Z$ ]] || exit 1
sha=$(cat "$backup/previous-sha")
source_dir=$(cat "$backup/previous-source")
[[ $sha =~ ^[a-f0-9]{40}$ && $source_dir == "/opt/btos-platform/releases/$sha" ]] || exit 1
[[ $(git -c safe.directory="$source_dir" -C "$source_dir" rev-parse HEAD) == "$sha" ]] || exit 1
[[ -z $(git -c safe.directory="$source_dir" -C "$source_dir" status --porcelain) ]] || exit 1
export PLATFORM_SHA="$sha"
exec 9>/run/btos-platform-deploy.lock
flock -n 9 || exit 1
overlay=()
if [[ -f /etc/btos-platform/catalog-compose.json ]]; then
  [[ ! -L /etc/btos-platform/catalog-compose.json && $(stat -c %u /etc/btos-platform/catalog-compose.json) == 0 ]] || exit 1
  [[ $(( 8#$(stat -c %a /etc/btos-platform/catalog-compose.json) & 8#022 )) == 0 ]] || exit 1
  overlay=(-f /etc/btos-platform/catalog-compose.json)
fi
# Restore the reviewed pin scope too: older code must never inherit a newly
# enabled pilot manifest whose freshness checks it does not implement.
python3 - "$backup/config.tgz" <<'PY'
import json,os,sys,tarfile
from pathlib import Path
with tarfile.open(sys.argv[1]) as archive:
    member=archive.getmember('btos-platform/pilot-releases.json')
    assert member.isfile() and member.size<=131072
    data=archive.extractfile(member).read()
    assert isinstance(json.loads(data),list)
path=Path('/etc/btos-platform/pilot-releases.json')
assert not path.is_symlink() and path.stat().st_uid==0
path.write_bytes(data)
os.chmod(path,0o644)
receipt=Path('/etc/btos-platform/pilot-approval-20261212.json')
if receipt.exists():
    value=json.loads(receipt.read_text());value['state']='rolled_back_to_checkpoint'
    receipt.write_text(json.dumps(value,indent=2))
PY
docker compose -f "$source_dir/deploy/compose.yaml" "${overlay[@]}" up -d --force-recreate --no-build --wait app
curl --fail --silent http://127.0.0.1:8088/api/platform/health
printf '%s\n' "$sha" >/etc/btos-platform/deployed-sha
ln -sfn "$source_dir" /opt/btos-platform/current
echo 'Code rollback complete; database unchanged. Restore database only after reviewed downtime plan.'
