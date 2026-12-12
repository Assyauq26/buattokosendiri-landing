# DEPLOYMENT BUATTOKOSENDIRI — HASIL AKHIR

Verified 12 December 2026, Asia/Jakarta. Status: **LIVE TERBATAS**.

- VPS: `43.173.1.205`, hostname `VM-0-14-ubuntu`.
- Production: https://buattokosendiri.web.id/.
- Deployed Git SHA: `48cecb0386b717d5d8d9570d66911979b5b2d21b`.
- Source repository: `Assyauq26/buattokosendiri-landing`.
- Branch: `codex/tencent-new-vps-platform`; pushed without force or Actions.
- Both platform containers running/healthy, zero restarts, unless-stopped policy.
- Both production PostgreSQL databases healthy and isolated; no DB port exposed.
- Runtime role platform_app has no superuser, CREATEDB or CREATEROLE privilege.
- Platform application published only on `127.0.0.1:8088`.
- DNS authoritative DomainNesia and public 1.1.1.1 return the new IPv4 address.
- Owner changed A record; WWW CNAME preserved. No email records changed.
- HTTPS validated externally for main and WWW domains; Let's Encrypt certificates
  expire 12 March 2027. WWW returns 301 to the main HTTPS domain.
- Landing, registration page, installation guide and PDF: HTTP 200.
- Health API: HTTP 200, `{ok:true,otpConfigured:false,installerEnabled:false}`.
- Empty OTP POST: HTTP 422 validation response, no account created or email sent.
- `.env` and server source requests: HTTP 404. Bootstrap: HTTP 503 while disabled.
- Registration remains pilot-only. RESEND_API_KEY is absent, so live OTP is not
  available. Provider credentials must be configured privately and a test sent
  only to the previously authorized recipient before seller onboarding is opened.
- Provisioning remains pinned to an empty approved list. No release approval,
  signing key, catalog, tenant verification, or agent identity was fabricated.
- Historical tenants have NOT been migrated. The accessible Helipod database
  returns no application tables; services list is empty; old Helipod VPS is
  terminated, and restore-point API reports NOT_SUBSCRIBED. Store/payment dumps
  found locally were not substituted for a central tenant backup. New platform
  contains zero sellers and zero stores. No old account or installation reset.
- Hubify homepage and `/api/v1/ready`: HTTP 200. Its app image ID matches the
  predeployment checkpoint. Source/frontend and database were not modified.
- Existing Caddy was reloaded, not stopped or recreated. Hubify Compose changes
  are confined to adding the proxy's external platform network; all app/database
  service fields remain unchanged. Unique Hubify upstream avoids `app` alias
  collision across projects. See the guarded proxy integration script.
- Memory: 1,043 / 1,967 MiB used, 924 MiB available; swap 124 / 1,987 MiB.
- Disk: approximately 15 / 40 GB used, 23 GB available (40%).
- Initial prechange checkpoint:
  `/var/backups/btos-migration/20261212T024415Z`.
- Proxy checkpoint:
  `/var/backups/btos-platform/20261212T024852Z`.
- Final complete backup:
  `/var/backups/btos-production/20261212T025558Z`.
- Dumps, media/config archives and Caddy certificate storage have checked
  SHA-256 manifests and root-only access. Both database dumps restored successfully
  on disposable PostgreSQL. Production databases were not restored or truncated.
- Backup timer active, daily at 03:00 WIB with up to five minutes jitter;
  latest manual service result success. No automatic retention deletion.
- An off-VPS copy is encrypted for the current Windows user using DPAPI at
  `C:\Users\HYPE AI\.codex\private\btos-recovery-20261212\production-backup.dpapi`.
  Directory ACL permits that Windows account only. Encryption/decryption hashes
  were compared, and the temporary plaintext archive was removed. Recovery of
  this copy requires that Windows user's DPAPI profile; it is not a portable
  password-encrypted archive. The local copy is a snapshot, not automatic sync.
- Code rollback checkpoint was made by the official activation script before
  the final deployment. Prior image/source remain available. Proxy rollback
  files and checksums are retained. No destructive rollback test was run.

## Verification

Build and JavaScript/Python/Bash syntax checks passed. Target identity negative
checks reject wrong hostname, wrong machine ID and old IP. Seller provisioning
rejects both central IPs. Node suite on a disposable internal PostgreSQL network:
40 passed, zero failed, two unrelated WhatsApp database suites skipped. Both DB
backup restores passed. A first container test attempt lacked the test-only
catalog script mount; adding that read-only mount resolved it without changing
production code. Local initial DB tests rejected the missing disposable database
configuration as intended; the database suite subsequently passed on the VPS.

No Playwright, Chromium automation, screenshots or browser tests were run.
No fake production account was created and no real email was sent.

## Manual UI checks for owner

Check landing navigation, registration page layout, guide and PDF, and continued
Hubify storefront/dashboard behavior. Complete OTP/login and the seller wizard
only after provider credentials, historical tenant reconciliation and installer
approvals are ready. This deployment does not claim these blocked flows work.

## Commits

1. `0d2ca50`: target identity guards, central-IP protection and initial pilot scope.
2. `51687f8`: checksum-gated shared proxy integration and pinned provisioning.
3. `48cecb0`: private backups and new-server recovery runbook (deployed).

The evidence-only follow-up commit does not change the deployed application.
