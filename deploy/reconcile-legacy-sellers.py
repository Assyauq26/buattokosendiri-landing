#!/usr/bin/env python3
"""Import authenticated historical evidence, never accounts, stores or credentials."""
import argparse
import json
import os
from pathlib import Path
import re
import stat
import subprocess
from uuid import UUID


def literal(value):
    return "'" + str(value).replace("'", "''") + "'"


def import_sql(manifest):
    assert set(manifest) == {'source_sha256', 'sellers', 'installations'}
    digest = manifest['source_sha256']
    assert re.fullmatch(r'[a-f0-9]{64}', digest)
    statements = ['BEGIN;', 'SELECT pg_advisory_xact_lock(5924261212);']
    ids = set()
    for row in manifest['sellers']:
        assert set(row) == {'id','email','email_verified','display_name','store_name'}
        identifier = str(UUID(row['id']))
        assert identifier not in ids
        ids.add(identifier)
        email = row['email'].strip().lower()
        assert len(email) <= 254 and re.fullmatch(r'[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,63}', email)
        assert type(row['email_verified']) is bool
        verified = 'true' if row['email_verified'] else 'false'
        values = ','.join([literal(identifier),literal(email),verified,literal(digest)])
        statements.append('INSERT INTO legacy_seller_recovery(source_id,email,source_verified,source_sha256) VALUES('+values+') ON CONFLICT(source_id) DO NOTHING;')
        statements.append("DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM legacy_seller_recovery WHERE source_id="+literal(identifier)+" AND email="+literal(email)+" AND source_verified="+verified+" AND source_sha256="+literal(digest)+") THEN RAISE EXCEPTION 'Legacy identity conflict'; END IF; END $$;")
    for row in manifest['installations']:
        allowed={'id','seller_id','display_name','domain','reserved_domain','status','version','created_at','updated_at','domain_verified_at'}
        assert set(row)==allowed
        identifier=str(UUID(row['id']))
        seller=str(UUID(row['seller_id']))
        assert seller in ids
        assert re.fullmatch(r'[a-z0-9.-]{1,253}',row['domain'])
        assert re.fullmatch(r'[A-Z_]{1,40}',row['status'])
        payload=json.dumps(row,sort_keys=True,separators=(',',':'))
        values=','.join(map(literal,[identifier,seller,row['domain'],row['status'],payload,digest]))
        statements.append('INSERT INTO legacy_installation_recovery(source_id,seller_source_id,domain,status,payload,source_sha256) VALUES('+values+') ON CONFLICT(source_id) DO NOTHING;')
        statements.append("DO $$ BEGIN IF NOT EXISTS(SELECT 1 FROM legacy_installation_recovery WHERE source_id="+literal(identifier)+" AND payload="+literal(payload)+"::jsonb AND source_sha256="+literal(digest)+") THEN RAISE EXCEPTION 'Legacy installation conflict'; END IF; END $$;")
    statements.extend(['COMMIT;'])
    return '\n'.join(statements)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('manifest',type=Path)
    parser.add_argument('--container',required=True,choices=['btos-legacy-audit-20261212','btos-platform-db-1'])
    parser.add_argument('--database',required=True,choices=['recovery_validation','platform'])
    args=parser.parse_args()
    assert os.geteuid()==0
    info=args.manifest.lstat()
    assert stat.S_ISREG(info.st_mode) and info.st_uid==0 and not info.st_mode & 0o077
    if args.container=='btos-platform-db-1':
        assert args.database=='platform'
        subprocess.run(['python3',str(Path(__file__).with_name('verify-target.py'))],check=True)
        user='platform_owner'
    else:
        assert args.database=='recovery_validation'
        user='postgres'
    manifest=json.loads(args.manifest.read_text())
    subprocess.run(['docker','exec','-i',args.container,'psql','-X','-q','-v','ON_ERROR_STOP=1','-U',user,'-d',args.database],input=import_sql(manifest),text=True,check=True,stdout=subprocess.DEVNULL)
    print(json.dumps({'historical_identities':len(manifest['sellers']),'historical_installations':len(manifest['installations']),'accounts_created':0,'stores_created':0,'credentials_imported':0}))


if __name__=='__main__':
    main()
