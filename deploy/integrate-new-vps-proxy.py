#!/usr/bin/env python3
"""One-time, checksum-gated additive routing on the reviewed new VPS."""
from pathlib import Path
import hashlib
import ipaddress
import json
import os
import subprocess
from datetime import datetime, timezone
from importlib.util import spec_from_file_location, module_from_spec


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def main():
    os.umask(0o077)
    source = Path(__file__).resolve().parent
    spec = spec_from_file_location('target', source / 'verify-target.py')
    target = module_from_spec(spec)
    spec.loader.exec_module(target)
    target.main()
    import fcntl
    with open('/run/single-store-operation.lock', 'w') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        integrate(source)


def integrate(source):
    caddy = Path('/etc/single-store/Caddyfile')
    compose = Path('/opt/single-store/deploy/compose.yaml')
    runtime = Path('/etc/btos-platform/runtime.env')
    originals = {path: path.read_bytes() for path in (caddy, compose, runtime)}
    expected = {
        caddy: 'caea1b30cb76d9431ab63cf4d5be8545f56725ca9272a3606f151081fc1de28f',
        compose: '2b5575d84917f268c2493a44722fee3efc681314ecccab0f844f0d41f63daf1a',
    }
    for path, digest in expected.items():
        assert hashlib.sha256(originals[path]).hexdigest() == digest, 'Baseline changed: stop for review'
    run('curl', '-fsS', 'http://127.0.0.1:3000/api/v1/ready', stdout=subprocess.DEVNULL)
    run('curl', '-fsS', 'http://127.0.0.1:8088/api/platform/health', stdout=subprocess.DEVNULL)
    network = json.loads(subprocess.check_output(['docker', 'network', 'inspect', 'btos-platform_web']))[0]
    proxy_ip = '172.21.255.254'
    assert ipaddress.ip_address(proxy_ip) in ipaddress.ip_network(network['IPAM']['Config'][0]['Subnet'])
    assert all(item.get('IPv4Address', '').split('/')[0] != proxy_ip for item in network['Containers'].values())
    document = json.loads(originals[compose])
    before_app = json.dumps(document['services']['app'], sort_keys=True)
    networks = document['services']['proxy']['networks']
    assert isinstance(networks, list) and networks == ['web']
    document['services']['proxy']['networks'] = {'web': {}, 'platform_web': {'ipv4_address': proxy_ip}}
    document['networks']['platform_web'] = {'external': True, 'name': 'btos-platform_web'}
    assert json.dumps(document['services']['app'], sort_keys=True) == before_app
    routing = originals[caddy].decode()
    assert routing.count('reverse_proxy app:3000') == 1
    routing = routing.replace('reverse_proxy app:3000', 'reverse_proxy single-store-app-1:3000')
    routing += '\n' + (source / 'Caddyfile.production').read_text()
    # Caddy overwrites untrusted incoming forwarding headers by default.
    env = dict(line.split('=', 1) for line in originals[runtime].decode().splitlines() if line and not line.startswith('#'))
    env.update(TRUST_PROXY='1', TRUST_PROXY_IP=proxy_ip, INSTALLER_RELEASE_POLICY='pinned')
    backup = Path('/var/backups/btos-platform') / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    backup.mkdir(mode=0o700, parents=True)
    for path, data in originals.items():
        (backup / (path.name + '.before-proxy')).write_bytes(data)
    (backup / 'SHA256SUMS').write_text(''.join(f'{hashlib.sha256(data).hexdigest()}  {path.name}.before-proxy\n' for path, data in originals.items()))
    run('docker', 'exec', '-i', 'single-store-proxy-1', 'caddy', 'validate', '--config', '/dev/stdin', '--adapter', 'caddyfile', input=routing.encode(), stdout=subprocess.DEVNULL)
    linked = False
    try:
        run('docker', 'network', 'connect', '--ip', proxy_ip, 'btos-platform_web', 'single-store-proxy-1')
        linked = True
        compose.write_text(json.dumps(document, indent=2) + '\n')
        run('docker', 'compose', '-f', str(compose), 'config', '--quiet')
        runtime.write_text(''.join(f'{key}={value}\n' for key, value in env.items()))
        sha = Path('/etc/btos-platform/deployed-sha').read_text().strip()
        release = Path('/opt/btos-platform/current').resolve()
        run('docker', 'compose', '-f', str(release / 'deploy/compose.yaml'), 'up', '-d', '--no-build', '--no-deps', '--wait', 'app', env={**os.environ, 'PLATFORM_SHA': sha})
        # Keep the bind-mounted inode; replacing this path would leave Caddy reading the old file.
        caddy.write_text(routing)
        run('docker', 'exec', 'single-store-proxy-1', 'caddy', 'reload', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile')
        run('curl', '-fsS', 'http://127.0.0.1:3000/api/v1/ready', stdout=subprocess.DEVNULL)
        run('curl', '-fsS', 'http://127.0.0.1:8088/api/platform/health', stdout=subprocess.DEVNULL)
    except Exception:
        for path, data in originals.items():
            path.write_bytes(data)
        if 'release' in locals():
            run('docker', 'compose', '-f', str(release / 'deploy/compose.yaml'), 'up', '-d', '--no-build', '--no-deps', '--wait', 'app', env={**os.environ, 'PLATFORM_SHA': sha})
        run('docker', 'exec', 'single-store-proxy-1', 'caddy', 'reload', '--config', '/etc/caddy/Caddyfile', '--adapter', 'caddyfile')
        if linked:
            run('docker', 'network', 'disconnect', 'btos-platform_web', 'single-store-proxy-1')
        raise
    print(f'Proxy integrated; Hubify app unchanged. Backup: {backup}')


if __name__ == '__main__':
    main()
