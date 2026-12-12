#!/usr/bin/env python3
"""Fail closed unless a root-controlled target matches this machine."""
import json
import os
from pathlib import Path
import re
import socket
import stat


def matches_target(config, hostname, machine_id):
    return (
        config.get('hostname') == hostname
        and config.get('machine_id') == machine_id
        and bool(re.fullmatch(r'[a-f0-9]{32}', machine_id))
        and (hostname, config.get('public_ipv4')) in {
            ('VM-0-14-ubuntu', '43.173.1.205'),
        }
    )


def main():
    if os.geteuid() != 0:
        raise SystemExit('Root operator required')
    path = Path('/etc/btos-platform-target.json')
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != 0 or info.st_mode & 0o022:
        raise SystemExit('Target identity must be a root-owned, non-writable regular file')
    config = json.loads(path.read_text())
    if not matches_target(config, socket.gethostname(), Path('/etc/machine-id').read_text().strip()):
        raise SystemExit('Deployment target identity mismatch')
    print('Authorized target identity verified')


if __name__ == '__main__':
    main()
