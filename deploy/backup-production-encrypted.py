#!/usr/bin/env python3
"""Root-only authenticated encrypted backup; no database rollback or reset."""
import fcntl,hashlib,json,os,secrets,shutil,sqlite3,subprocess,tarfile,tempfile,time
from pathlib import Path
from cryptography.hazmat.primitives.ciphers import Cipher,algorithms,modes

AAD=b'BTOS production backup v2'
HEADER=b'BTOSGCM2'

def seal(source,destination,key):
    nonce=secrets.token_bytes(12);enc=Cipher(algorithms.AES(key),modes.GCM(nonce)).encryptor()
    enc.authenticate_additional_data(AAD)
    with source.open('rb') as src,destination.open('xb') as out:
        out.write(HEADER+nonce)
        while raw:=src.read(1024*1024):out.write(enc.update(raw))
        out.write(enc.finalize());out.write(enc.tag);out.flush();os.fsync(out.fileno())

def unseal(source,destination,key):
    with source.open('rb') as src,destination.open('xb') as out:
        if src.read(8)!=HEADER:raise RuntimeError('backup format')
        nonce=src.read(12);src.seek(-16,2);tag=src.read(16)
        remaining=src.tell()-16-20;src.seek(20)
        dec=Cipher(algorithms.AES(key),modes.GCM(nonce,tag)).decryptor();dec.authenticate_additional_data(AAD)
        while remaining:
            raw=src.read(min(1024*1024,remaining));remaining-=len(raw)
            if not raw:raise RuntimeError('truncated backup')
            out.write(dec.update(raw))
        out.write(dec.finalize())

def sha(path):
    with path.open('rb') as file:return hashlib.file_digest(file,'sha256').hexdigest()

def backup():
    if os.geteuid()!=0:raise RuntimeError('root required')
    os.umask(0o077)
    subprocess.run(['python3','/opt/btos-platform/operator/verify-target.py'],check=True)
    locks=[]
    for name in ['btos-platform-deploy','single-store-operation','btos-catalog-recovery']:
        lock=open('/run/'+name+'.lock','w');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB);locks.append(lock)
    keydir=Path('/etc/btos-backup-secrets');keydir.mkdir(mode=0o700,exist_ok=True)
    keyfile=keydir/'production-aes256.key'
    if not keyfile.exists():
        with keyfile.open('xb') as file:file.write(secrets.token_bytes(32))
    if any(p.is_symlink() or p.stat().st_uid!=0 or p.stat().st_mode&0o077 for p in [keydir,keyfile]):raise RuntimeError('unsafe encryption key permissions')
    key=keyfile.read_bytes();assert len(key)==32
    root=Path('/var/backups/btos-encrypted');root.mkdir(mode=0o700,exist_ok=True)
    if shutil.disk_usage(root).free<3*1024**3:raise RuntimeError('insufficient backup space')
    stamp=time.strftime('%Y%m%dT%H%M%SZ',time.gmtime());destination=root/(stamp+'.tar.gz.aesgcm')
    with tempfile.TemporaryDirectory(prefix='.staging-',dir=root) as temp:
        stage=Path(temp)
        for name,container,user,database in [('platform','btos-platform-db-1','platform_owner','platform'),('hubify','single-store-db-1','postgres','store')]:
            path=stage/(name+'.dump')
            with path.open('wb') as out:subprocess.run(['docker','exec',container,'pg_dump','-U',user,'-d',database,'-Fc'],stdout=out,stderr=subprocess.DEVNULL,check=True)
            with path.open('rb') as inp:subprocess.run(['docker','exec','-i',container,'pg_restore','--list'],stdin=inp,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        config=json.loads(Path('/etc/single-store/updater/config.json').read_text())
        with sqlite3.connect('file:'+config['database']+'?mode=ro',uri=True) as src,sqlite3.connect(stage/'updater-state.sqlite') as dst:src.backup(dst)
        private_paths=['etc/btos-platform','etc/btos-platform-target.json','etc/single-store','etc/btos-release-signing','etc/btos-release-catalog','opt/single-store/deploy','var/lib/single-store/media','var/backups/btos-legacy-recovery']
        private_paths+=['opt/btos-platform/operator','etc/systemd/system/btos-recovery-catalog.service','etc/systemd/system/btos-recovery-catalog.timer','etc/systemd/system/btos-production-backup.service','etc/systemd/system/btos-production-backup.timer']
        statepath=Path(config['database']).parent
        private_paths.append(str(statepath).lstrip('/'))
        with tarfile.open(stage/'private-config-media-state.tgz','w:gz') as tar:
            for path in private_paths:
                if Path('/',path).exists():tar.add('/'+path,arcname=path)
        subprocess.run(['docker','run','--rm','--network','none','-v','single-store_caddy_data:/data:ro','-v','single-store_caddy_config:/config:ro','-v',str(stage)+':/backup','--entrypoint','tar','caddy:2-alpine','-czf','/backup/caddy-storage.tgz','-C','/','data','config'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,check=True)
        manifest={'format':2,'createdAt':stamp,'platformSha':Path('/etc/btos-platform/deployed-sha').read_text().strip(),'storeVersion':json.loads(Path('/etc/single-store/version.json').read_text()),'files':{p.name:sha(p) for p in stage.iterdir()},'restoreSqlite':'updater-state.sqlite is authoritative; do not restore copied live WAL files','masterKeyCustody':'separate owner-only key; off-host DPAPI custody required'}
        (stage/'manifest.json').write_text(json.dumps(manifest,indent=2))
        plain=stage/'payload.tar.gz'
        with tarfile.open(plain,'w:gz') as tar:
            for p in stage.iterdir():
                if p!=plain:tar.add(p,arcname=p.name)
        seal(plain,destination,key)
        restored=stage/'verification.tar.gz';unseal(destination,restored,key)
        assert sha(restored)==sha(plain)
        with tarfile.open(restored) as tar:assert {'platform.dump','hubify.dump','updater-state.sqlite','manifest.json'}<=set(tar.getnames())
        receipt={'format':2,'file':destination.name,'ciphertextSha256':sha(destination),'authenticatedRoundTrip':True,'keyIncluded':False,'databaseDumpInventoryVerified':True,'sqliteConsistentSnapshot':True,'productionSha':manifest['platformSha']}
        (root/(stamp+'.json')).write_text(json.dumps(receipt,indent=2))
        (root/'latest').write_text(str(destination)+'\n')
        print(json.dumps(receipt))

if __name__=='__main__':
    try:backup()
    except Exception:raise SystemExit('Encrypted backup failed; preserve operator staging and inspect privately')
