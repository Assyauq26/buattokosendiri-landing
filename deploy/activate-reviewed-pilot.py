from pathlib import Path
import json, os, subprocess, fcntl
from datetime import datetime, timezone
os.umask(0o077)
assert os.geteuid()==0
lock=open('/run/btos-platform-deploy.lock','w')
fcntl.flock(lock,fcntl.LOCK_EX | fcntl.LOCK_NB)
subprocess.run(['python3',str(Path('/opt/btos-platform/current').resolve()/'deploy/verify-target.py')],check=True)
root=Path('/etc/btos-platform')
sha=(root/'deployed-sha').read_text().strip()
assert sha=='cd687e61bf61193ef04030b5f3edcaecc0263fc0'
release=json.loads(subprocess.check_output(['docker','run','--rm','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges:true','--memory','128m','--pids-limit','32','btos-platform:'+sha,'node','server/latest-installer-cli.mjs']))
assert release['repository']=='Assyauq26/buattokoonline' and release['version']=='v1.9.2'
assert release['sha']=='d9baa765fb59572b2f51917a02a52b1fe30aa506'
assert release['source']=='github-stable' and release['approved'] is True
assert release['asset']['digest']=='141fbdab97353f6def26aa7501aac3e953d58e0afbbc0f12acdcb9cd1efba56f'
assert release['asset']['size']==8782998
env=dict(line.split('=',1) for line in (root/'runtime.env').read_text().splitlines() if line and not line.startswith('#'))
assert env['SELLER_PILOT_ONLY']=='1' and env['INSTALLER_RELEASE_POLICY']=='pinned'
assert len([email for email in env['INSTALLER_TEST_EMAILS'].split(',') if email.strip()])==1
target=root/'pilot-releases.json'
previous=target.read_bytes()
assert json.loads(previous)==[]
checkpoint=Path('/var/backups/btos-legacy-recovery')/('pilot-releases.before-activation.'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
with checkpoint.open('xb') as file: file.write(previous)
receipt={'state':'prepared','activatedAt':None,'authorization':'Owner requested bounded pilot provisioning; separate new-VPS installation test waived by owner','release':release,'officialArchiveFilesVerified':True,'publicProvisioning':False,'updaterSignatureChecksChanged':False,'catalogSignatureAvailable':False,'mode':'existing explicitly-approved pinned pilot mechanism; updater signing remains required','pilotRecipientCount':1}
(root/'pilot-approval-20261212.json').write_text(json.dumps(receipt,indent=2))
target.write_text(json.dumps([release],indent=2)+'\n')
target.chmod(0o644)
source=Path('/opt/btos-platform/current').resolve()
try:
    subprocess.run(['docker','compose','-f',str(source/'deploy/compose.yaml'),'up','-d','--force-recreate','--no-deps','--no-build','--wait','app'],env={**os.environ,'PLATFORM_SHA':sha},check=True)
    with __import__('urllib.request',fromlist=['urlopen']).urlopen('http://127.0.0.1:8088/api/platform/health',timeout=10) as response:
        status=json.load(response)
    assert status['ok'] and status['otpConfigured'] and status['installerEnabled']
except Exception:
    target.write_bytes(previous)
    subprocess.run(['docker','compose','-f',str(source/'deploy/compose.yaml'),'up','-d','--force-recreate','--no-deps','--no-build','--wait','app'],env={**os.environ,'PLATFORM_SHA':sha},check=True)
    receipt['state']='failed_and_restored'
    (root/'pilot-approval-20261212.json').write_text(json.dumps(receipt,indent=2))
    raise
receipt.update(state='active',activatedAt=datetime.now(timezone.utc).isoformat())
(root/'pilot-approval-20261212.json').write_text(json.dumps(receipt,indent=2))
print(json.dumps({'pilot_enabled':True,'version':release['version'],'public_registration':False,'public_provisioning':False,'new_installs_executed':0}))
