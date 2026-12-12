# VPS recovery — 12 December 2026

Production target: ubuntu@43.173.1.205, VM-0-14-ubuntu, Ubuntu 24.04.
Use the existing passphrase-protected Windows key `~/.ssh/hubify_vps_new`.
Load it into the local SSH agent interactively. Never put the passphrase in a
command, repository, log, or chat. The old Tencent VPS is not a dependency.

## Target and release guards

`deploy/verify-target.py` requires root and a root-owned, non-writable regular
`/etc/btos-platform-target.json`. Its hostname and machine_id must match the
actual machine, and the hostname/IP pair must be the reviewed new target.
Create this file only after checking the SSH host identity, hostname, machine ID,
and public address. The machine ID is an identity pin, not a password.

Deploy a clean exact Git checkout at `/opt/btos-platform/releases/<full-SHA>`
using `sudo bash deploy/activate-platform.sh <full-SHA>`. First initialization
also requires `PLATFORM_PILOT_EMAILS` containing the authorized pilot email(s).
Existing credentials are never regenerated. Initialization enables pilot-only
registration and pins an empty release list: OTP must be configured separately,
and provisioning stays unavailable until reviewed releases are approved.

PostgreSQL 16 is project `btos-platform`, persistent volume
`btos-platform_platform_db`, internal database network, no published DB port.
`platform_app` is a non-superuser without CREATEDB or CREATEROLE. The owner
credential is used only for initialization, official migrations, and backups.
The app binds `127.0.0.1:8088` and uses a distinct database and AUTH_SECRET.

## Shared proxy

`integrate-new-vps-proxy.py` is a one-time, exact-baseline-checksum guarded
operation. It validates Caddy before reload and backs up every changed file.
It preserves all Hubify app/database settings and media, adds only an external
`btos-platform_web` attachment to the existing proxy's Compose configuration,
and connects the running proxy without recreating it. Caddy's Hubify upstream
uses `single-store-app-1:3000` to avoid the duplicate `app` DNS alias across
two Compose networks. Existing Hubify routing and updater paths remain intact.

Caddy has fixed platform-network IP `172.21.255.254`. Only that exact peer is
trusted by platform `TRUST_PROXY_IP`; Caddy's default untrusted-client forwarding
header policy is retained. Review both network membership and that address
before changing network allocation. The added Compose attachment persists
future proxy recreation. No second proxy binds 80/443.

DNS: A `@` → `43.173.1.205`, CNAME `www` → `buattokosendiri.web.id`.
Nameservers are DomainNesia. Preserve all email records. Check authoritative DNS
and public resolvers; verify HTTPS with certificate validation, never `curl -k`.
No browser automation is required or authorized for this recovery.

## Backup and rollback

`backup-platform-and-hubify.sh` takes both operation locks, checks free disk,
creates PostgreSQL custom-format dumps, media and configuration archives, and
copies Caddy certificate storage read-only. Dumps are checked with pg_restore
and archives receive SHA-256 checksums. Files are root-only beneath
`/var/backups/btos-production/<UTC timestamp>`. This is an on-host backup;
encrypted off-host storage is still required for loss of the VPS itself.
No automatic retention deletion is performed. Monitor disk before backups.

Install the reviewed backup script and verify-target.py root-only under
`/opt/btos-platform/operator/`; a systemd timer may run it daily at 03:00 WIB.
Restore verification must use disposable PostgreSQL, never the live databases.

Code rollback: `deploy/rollback-platform.sh <backup-directory>` from the reviewed
operator checkout. This restores the previous app image/SHA without resetting
the database. For initial deployment, stop only platform app. Never use down -v.
Proxy rollback uses the `*.before-proxy` copies and their SHA256SUMS in the
proxy checkpoint: restore the Caddyfile into its existing bind-mounted inode,
restore the original Hubify Compose and platform environment, validate and reload
Caddy, recreate only the platform app, then disconnect only the added platform
network. Keep all database volumes, media and Caddy certificate volumes.
Do not run a destructive production rollback test.

## Recovery limits and evidence

The Helipod connector currently exposes one PostgreSQL 17 database with no
application tables returned by read-only information_schema queries, no services,
and an old VPS marked terminated. Its backup API reports NOT_SUBSCRIBED.
Historical TENCENT-M1.md records three registration entries, two installer sellers
and one installation; those historical counts have not been recovered in this
deployment. Local store/payment dumps are not central-platform tenant backups.
Do not import them into the platform or fabricate verified accounts.

The new platform initially contains zero sellers/stores. This is a new isolated
database, not a successful migration of historical tenants. Keep registration
restricted until recovery/reconciliation and email configuration are resolved.
No real OTP is sent during technical verification. Provider credentials are
missing on the new host; health must accurately report otpConfigured=false.
The approved pinned installer list stays empty; no approval is synthesized.

Build/syntax checks and Node tests are non-browser. Integration tests use a
temporary internal Docker network and a disposable PostgreSQL database named
platform_m1_test. Do not point tests at production; the suite truncates fixtures.
