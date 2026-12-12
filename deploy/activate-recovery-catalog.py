import fcntl,json,os,subprocess,urllib.request
from pathlib import Path
os.umask(0o077)
lock=open('/run/btos-platform-deploy.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
subprocess.run(['python3','/opt/btos-platform/operator/verify-target.py'],check=True)
root=Path('/etc/btos-platform');sha=(root/'deployed-sha').read_text().strip()
assert sha=='cd687e61bf61193ef04030b5f3edcaecc0263fc0'
store_image=subprocess.check_output(['docker','inspect','single-store-app-1','--format','{{.Image}}'])
platform_image=subprocess.check_output(['docker','inspect','btos-platform-app-1','--format','{{.Image}}'])
overlay=root/'catalog-compose.json';assert not overlay.exists()
snapshot=Path('/var/backups/btos-legacy-recovery/catalog-activation-20261212');snapshot.mkdir(mode=0o700)
(snapshot/'runtime.env').write_bytes((root/'runtime.env').read_bytes())
Path('/etc/btos-release-catalog').chmod(0o755)
overlay.write_text(json.dumps({'services':{'app':{'environment':{'STORE_SIGNED_CATALOG_FILE':'/run/store-catalog/catalog.json','STORE_CATALOG_PUBLIC_KEYS_FILE':'/run/store-catalog/trust.json'},'volumes':['/etc/btos-release-catalog:/run/store-catalog:ro']}}}))
source=Path('/opt/btos-platform/current').resolve()
base=['docker','compose','-f',str(source/'deploy/compose.yaml')]
env={**os.environ,'PLATFORM_SHA':sha}
try:
    subprocess.run(base+['-f',str(overlay),'config','--quiet'],env=env,check=True)
    subprocess.run(base+['-f',str(overlay),'up','-d','--force-recreate','--no-deps','--no-build','--wait','app'],env=env,check=True)
    with urllib.request.urlopen('http://127.0.0.1:8088/api/platform/store-releases',timeout=15) as r:
        assert r.status==200
        envelope=json.load(r);assert envelope['keyId']=='btos-release-202612-recovery'
    mounts=json.loads(subprocess.check_output(['docker','inspect','btos-platform-app-1']))[0]['Mounts']
    assert not any('signing' in m['Source'] for m in mounts)
    assert subprocess.check_output(['docker','inspect','btos-platform-app-1','--format','{{.Image}}'])==platform_image
    assert subprocess.check_output(['docker','inspect','single-store-app-1','--format','{{.Image}}'])==store_image
except Exception:
    overlay.rename(snapshot/'failed-overlay.json')
    subprocess.run(base+['up','-d','--force-recreate','--no-deps','--no-build','--wait','app'],env=env,check=True)
    raise
print('Signed empty catalog active; unchanged platform image; Hubify image preserved')
