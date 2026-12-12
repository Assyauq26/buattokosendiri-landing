import importlib.util,json,secrets,sqlite3,subprocess,tarfile,tempfile,time
from pathlib import Path
spec=importlib.util.spec_from_file_location('backup','/opt/btos-platform/operator/backup-production-encrypted.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
path=Path('/var/backups/btos-encrypted/latest').read_text().strip();name='btos-encrypted-restore-'+secrets.token_hex(4)
created=False
try:
    with tempfile.TemporaryDirectory(prefix='encrypted-restore-',dir='/var/backups/btos-encrypted') as temp:
        root=Path(temp);plain=root/'decrypted.tgz';mod.unseal(Path(path),plain,Path('/etc/btos-backup-secrets/production-aes256.key').read_bytes())
        with tarfile.open(plain) as tar:tar.extractall(root,filter='data')
        manifest=json.loads((root/'manifest.json').read_text())
        for filename,sha in manifest['files'].items():assert mod.sha(root/filename)==sha
        with sqlite3.connect(root/'updater-state.sqlite') as db:
            assert db.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
            sqlite_meta=dict(db.execute('SELECT key,value FROM meta'))
        with tarfile.open(root/'private-config-media-state.tgz') as tar:
            names=set(tar.getnames())
            assert 'etc/btos-release-signing/btos-release-202612-recovery.pem' in names
            assert 'etc/single-store/runtime.env' in names
        subprocess.run(['docker','run','-d','--name',name,'--network','none','--memory','128m','--tmpfs','/var/lib/postgresql/data:size=256m','-e','POSTGRES_HOST_AUTH_METHOD=trust','-e','POSTGRES_DB=restore_platform','postgres:16-bookworm'],check=True,stdout=subprocess.DEVNULL);created=True
        for attempt in range(30):
            if subprocess.run(['docker','exec',name,'pg_isready','-h','127.0.0.1','-U','postgres','-d','restore_platform'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0:break
            time.sleep(1)
        for database,filename in [('restore_platform','platform.dump'),('restore_hubify','hubify.dump')]:
            if database!='restore_platform':subprocess.run(['docker','exec',name,'createdb','-U','postgres',database],check=True)
            with (root/filename).open('rb') as inp:
                result=subprocess.run(['docker','exec','-i',name,'pg_restore','-U','postgres','-d',database,'--no-owner','--no-privileges','--exit-on-error'],stdin=inp,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            if result.returncode:
                Path('/var/backups/btos-legacy-recovery/encrypted-restore-error.private.txt').write_bytes(result.stderr)
                raise RuntimeError('Restore failed; root-only diagnostic saved')
        query='SELECT (SELECT count(*) FROM sellers),(SELECT count(*) FROM legacy_seller_recovery),(SELECT count(*) FROM legacy_seller_recovery WHERE linked_seller_id=source_id),(SELECT count(*) FROM legacy_installation_recovery);'
        counts=subprocess.check_output(['docker','exec',name,'psql','-U','postgres','-d','restore_platform','-Atc',query],text=True).strip();assert counts=='1|2|1|1'
        receipt=dict(encryptedBackup=path,authenticatedDecryption=True,allFileDigestsVerified=True,bothDatabasesRestored=True,historicalIdentities=2,linkedOriginalUuid=1,historicalInstallations=1,sqliteIntegrity='ok',updaterSequence=sqlite_meta.get('sequence','0'),signingAndAppKeysIncluded=True,productionDatabaseModified=False)
        Path('/var/backups/btos-legacy-recovery/encrypted-restore-result.json').write_text(json.dumps(receipt,indent=2));print(json.dumps(receipt))
finally:
    if created:subprocess.run(['docker','rm','-f',name],check=True,stdout=subprocess.DEVNULL)
