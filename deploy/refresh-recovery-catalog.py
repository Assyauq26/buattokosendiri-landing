#!/usr/bin/env python3
"""Root-only empty-genesis recovery publisher. Never approves a release.

An explicit owner-authorized tenant trust recovery is required separately.
Refresh preserves authenticated release history and revocations via the signer.
No signing key is mounted in the web application.
"""
import argparse, base64, fcntl, json, os, subprocess, time
from pathlib import Path

KEY_ID='btos-release-202612-recovery'
KEY_DIR=Path('/etc/btos-release-signing')
CATALOG=Path('/etc/btos-release-catalog')
IMAGE='sha256:a485c0f96408aa0c45b8d60f223851772b3851e17b99018a3d626f40993f3f92'
SCRIPT=Path('/opt/btos-platform/operator/sign-store-catalog.mjs')

def publish(initialize=False):
    if os.geteuid()!=0:raise RuntimeError('root required')
    os.umask(0o077)
    subprocess.run(['python3','/opt/btos-platform/operator/verify-target.py'],check=True)
    with open('/run/btos-catalog-recovery.lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        key=KEY_DIR/(KEY_ID+'.pem');destination=CATALOG/'catalog.json'
        KEY_DIR.mkdir(mode=0o700,exist_ok=True);CATALOG.mkdir(mode=0o755,exist_ok=True)
        CATALOG.chmod(0o755)
        if KEY_DIR.stat().st_mode&0o077:raise RuntimeError('unsafe key directory')
        if initialize:
            if destination.exists():raise RuntimeError('genesis already exists; use refresh')
            if not key.exists():subprocess.run(['openssl','genpkey','-algorithm','ED25519','-out',str(key)],check=True,capture_output=True)
            key.chmod(0o600)
            pub=subprocess.check_output(['openssl','pkey','-in',str(key),'-pubout'],text=True)
            (CATALOG/'recovery-public.pem').write_text(pub)
            old=json.loads(Path('/etc/single-store/updater/trust.json').read_text())
            if KEY_ID in old:raise RuntimeError('root already recovered; review state')
            (CATALOG/'trust.json').write_text(json.dumps({**old,KEY_ID:pub},indent=2)+'\n')
            payload=dict(format=2,repository='Assyauq26/buattokoonline',sequence=1,releases=[],revoked=[])
        else:
            if not key.exists() or not destination.exists():raise RuntimeError('explicit recovery genesis required')
            previous=json.loads(destination.read_text())
            if previous['keyId']!=KEY_ID:raise RuntimeError('unexpected catalog signer')
            payload=json.loads(base64.b64decode(previous['payload'],validate=True))
            payload['sequence']+=1
        if key.stat().st_mode&0o077:raise RuntimeError('unsafe key permissions')
        now=int(time.time());payload.update(issuedAt=now,expiresAt=now+2*86400)
        # Public input contains no secrets. Existing signer authenticates the
        # prior envelope before accepting any history or sequence change.
        source=CATALOG/'refresh-input.json';source.write_text(json.dumps(payload))
        try:
            subprocess.run(['docker','run','--rm','--user','0:0','--network','none','--read-only','--cap-drop','ALL',
                '--security-opt','no-new-privileges:true','--memory','128m','--cpus','0.5',
                '-v',str(SCRIPT)+':/operator/sign.mjs:ro','-v',str(KEY_DIR)+':/signing:ro',
                '-v',str(CATALOG)+':/catalog','--entrypoint','node',IMAGE,'/operator/sign.mjs',
                '/catalog/refresh-input.json','/signing/'+key.name,KEY_ID,'/catalog/catalog.json'],check=True,capture_output=True)
            for name in ['catalog.json','trust.json','recovery-public.pem']:(CATALOG/name).chmod(0o644)
        finally:source.unlink(missing_ok=True)
        print(json.dumps({'keyId':KEY_ID,'sequence':payload['sequence'],'releases':len(payload['releases']),'privateKeyInWebApp':False}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--initialize-authorized-empty-genesis',action='store_true')
    args=parser.parse_args()
    try:publish(args.initialize_authorized_empty_genesis)
    except Exception:raise SystemExit('Catalog publication failed closed; inspect root-only operator files')
