from pathlib import Path
import subprocess, hashlib, os
os.umask(0o077)
source=Path('/opt/btos-platform/current').resolve()
subprocess.run(['python3',str(source/'deploy/verify-target.py')],check=True)
path=Path('/etc/single-store/Caddyfile')
before=path.read_bytes()
marker='buattokosendiri.web.id, www.buattokosendiri.web.id {\n'
text=before.decode()
assert text.count(marker)==1
assert '@operatorOnly' not in text
replacement=marker+'  @operatorOnly path /api/platform/internal /api/platform/internal/*\n  respond @operatorOnly 404\n'
after=text.replace(marker,replacement).encode()
subprocess.run(['docker','exec','-i','single-store-proxy-1','caddy','validate','--config','/dev/stdin','--adapter','caddyfile'],input=after,check=True,stdout=subprocess.DEVNULL)
backup=Path('/var/backups/btos-legacy-recovery/Caddyfile.before-internal-guard')
with backup.open('xb') as stream: stream.write(before)
try:
    assert path.read_bytes()==before
    path.write_bytes(after)
    subprocess.run(['docker','exec','single-store-proxy-1','caddy','reload','--config','/etc/caddy/Caddyfile','--adapter','caddyfile'],check=True)
    subprocess.run(['curl','-fsS','https://hubify.web.id/api/v1/ready'],check=True,stdout=subprocess.DEVNULL)
except Exception:
    path.write_bytes(before)
    subprocess.run(['docker','exec','single-store-proxy-1','caddy','reload','--config','/etc/caddy/Caddyfile','--adapter','caddyfile'],check=True)
    raise
print('Operator-only endpoints blocked at public proxy; Hubify remains healthy')
