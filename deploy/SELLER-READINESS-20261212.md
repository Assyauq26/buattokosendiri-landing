# Seller readiness — 12 December 2026

**Status: LIVE PILOT, not unrestricted production distribution.**

Platform https://buattokosendiri.web.id and Hubify https://hubify.web.id are online
with valid HTTPS. Platform application SHA is
`cd687e61bf61193ef04030b5f3edcaecc0263fc0`. Operations-only and evidence commits
are later than that application image. No application reinstall was performed.

## Historical sellers

Read-only Helipod audit found an accessible PostgreSQL 17 database with zero
application tables, no services, a terminated old VPS and no subscribed restore
points. A further local search located owner-held authenticated AES-256-GCM
backups from November. Ciphertext/cleartext hashes, GCM authentication and sizes
were checked before recovery. Originals and their encryption key were preserved.

The registration-controller snapshot contains two verified seller identities
with distinct emails and one Hubify installation marked DRAFT. A second control
snapshot contains a subset (one of the same UUIDs). Historical registration form
entries mentioned in the November runbook (three entries) were not present in
these recovered dumps; they are not claimed recovered.

Snapshots were restored only into isolated, networkless PostgreSQL 17. The
selected non-secret fields were reconciled twice into a separate validation
database before importing historical evidence into the production PostgreSQL 16
recovery tables. Imports preserve source UUIDs and source SHA-256, are idempotent,
reject conflicting source IDs, and do not create accounts, stores or agents.
Sessions, OTP hashes, passwords and device credentials were not imported.

Production contains two historical identity records and one historical DRAFT
installation. Historical verification alone cannot authenticate. Fresh OTP now
links a returning seller to the original UUID. Ambiguous emails or UUID conflicts
fail closed. The owner completed the authorized mailbox test; server validation
confirmed one real account/session with the original seller UUID, and no admin
role inheritance. The other historical identity is retained for future login.

Private full inventory and source snapshots are root-only under
`/var/backups/btos-legacy-recovery/`; email/profile data is not committed here.
The historical installation's `version=1` is a record revision, not an application
version. Its domain is Hubify, but DRAFT/domain-unverified metadata was not turned
into an active agent or duplicate store. Current Hubify independently reports
1.9.2 / source 70de20d and remains on its original healthy container image.

## Email and authentication

The existing Resend credential was recovered from an authenticated encrypted
configuration archive, validated against Resend, and installed privately with
root-only permissions. No key was created or printed. Sender remains the fixed
Buattokosendiri OTP identity. Resend reports the domain, SPF CNAMEs and DKIM
verified; authoritative DNS has DMARC. No email DNS records were changed.

One API OTP test was sent to the previously authorized mailbox only and returned
HTTP 200. The owner separately received the code and completed web login. The
server confirmed the consumed challenge and preserved UUID. OTP remains ten
minutes, five attempts, with request/IP/email/provider quotas. Sessions retain
HttpOnly/Secure/SameSite cookie controls and twelve-hour expiry. AUTH_SECRET was
not rotated. Existing authenticated owner sessions survived app recreation.

Registration remains restricted to the authorized pilot allowlist. This report
does not claim public registration is enabled.

## Provisioning pilot

Owner explicitly declined a separate new-VPS installation test. No fresh VPS
was requested again and no seller installation was executed. Isolated API/agent
tests cover duplicate pairing, concurrent provisioning, revocation/generation,
DNS, HTTPS/admin completion evidence, retry/recovery and existing-store guards.

Provisioning is configured active for the one authorized pilot email using the
existing reviewed pinned mechanism and the already published official v1.9.2:

- Commit `d9baa765fb59572b2f51917a02a52b1fe30aa506`.
- Official asset SHA-256 `141fbdab97353f6def26aa7501aac3e953d58e0afbbc0f12acdcb9cd1efba56f`.
- Asset size 8,782,998 bytes; package manifest and every file hash checked.

The activation operator verifies the exact current official release, target,
scope and checksums and records confirmed activation privately. Config-only
changes force recreation of the platform app so its manifest is actually
reloaded. Issuance rechecks GitHub latest; mismatch/outage fails closed. The
reviewed pin cannot be used in public scope. Existing jobs retain their issued
release rather than changing during installation. The owner-authorized pin is
not represented as a cryptographically signed catalog.

Public provisioning stays closed. No fake production store/job was created.
Hubify and other existing websites were not reinstalled. Bootstrap downloads now
return 200, but anonymous pairing is rejected and scope remains pilot-only.
Store mail-relay provisioning remains disabled; platform OTP recovery does not
claim that separate tenant service has been restored.

## Updater and Dark Jeans

Hubify updater daemon is active. The original private signing key and authenticated
catalog history have not been recovered. Public updater catalog therefore returns
503. Existing trust `btos-release-202611` is unchanged. Archived session/agent
private keys do not match it and were not reused. No signature check was disabled,
new trust root generated, catalog approval fabricated, or tenant updated.

Dark Jeans v1.9.3 is an unpublished package candidate at
`f41e207b9446923980c4034377ae9580c644cd35`, based on requested feature source
`70de20dff37b90819392b0681c6677b6e82120f4`. Package SHA-256 is
`2484fa0564818b80b024182a3506c2ee4e1b7e7d1757bca6b52d22f708c5e3ea`.
Initial upgrade scope is v1.9.2 only. All 35 migration SQL files, Prisma schema,
dependencies, installer/updater code and public trust match official v1.9.2.

Linux Node 22.24.0 image build passed without changing Hubify's image. The complete
Linux unit suite passed: 786 tests, two skips; Windows also passed 783 with five
platform-dependent skips. Lint passed with existing warnings and no errors.
Updater service tests: 34 passed; agent enrollment: three passed; fresh-install
guards: two passed. Platform integration suite: 43 passed, two unrelated WA suites
skipped, against disposable PostgreSQL only. Both database backup restores passed.

Fixture-only maintenance corrected a server-action mock, outdated extractor/data
path isolation, and a payment expiry test's reference clock. Payment runtime code
was not changed. Classic/Immersive configuration preservation, dynamic banner
modes, footer validation and voucher eligibility have non-browser coverage.
No Playwright, browser automation or live theme switching was used.

No public v1.9.3 tag, fleet update or candidate activation was performed. Manual
theme acceptance and controlled update acceptance remain release gates.

## Backup and rollback

Final private backup: `/var/backups/btos-production/20261212T035650Z`, including
both databases, media, both app configurations, Caddy certificates and historical
recovery snapshots. All hashes passed. Both dumps restored successfully on
networkless disposable PostgreSQL 16; restored counts were one current account,
two historical identities, one original-UUID login and one historical installation.
Production databases were never reset or restored.

Daily backup timer remains active at 03:00 WIB (up to five minutes jitter). An
additional snapshot is encrypted for the current Windows user's DPAPI profile:
`C:\Users\HYPE AI\.codex\private\btos-recovery-20261212\production-pilot-backup.dpapi`.
The owner-only directory ACL and encryption round trip were checked; temporary
plaintext transfer was removed. This off-host copy is not automatic daily sync.

Code rollback checkpoint: `/var/backups/btos-platform/20261212T035254Z`.
The previous image/clean exact source are present. The reviewed operator at
`/opt/btos-platform/operator/rollback-platform.sh` also restores the checkpoint's
pilot manifest before recreating only the platform app, preventing older code
from inheriting a newer enabled pin. This checkpoint restores an empty pin list.
Checkpoint parsing, shell syntax and retained image/source were validated;
no production rollback was executed. Database/media/Caddy volumes are preserved.

## Remaining owner-dependent work

Restore the original signer `/etc/btos-release-signing/btos-release-202611.pem`
and authenticated `/etc/btos-release-catalog/catalog.json` plus trust/history via
private storage, or authorize a separately reviewed trust-rotation plan. Never
send the private key in chat. Publisher recovery and a signed pilot update will
then be validated before distribution. Missing history must not be replaced by
invented approvals, revocations or catalog sequence numbers.

Manually check Dark Jeans/Classic/Immersive presentation and the editor. A separate
new-VPS installation test is waived by the owner and is not a pending requirement.
If the three historical registration form entries are required, an additional
valid source snapshot is still needed; none was fabricated.

## Commits

Platform branch `codex/tencent-new-vps-platform`:

- `3d5b318` — historical identity reconciliation gated by fresh OTP.
- `bfb3f24` — private recovery backups and protected internal routes.
- `cd687e6` — fresh, bounded official-release pilot pin (application deployed).
- `1d080e2`, `7f86897`, `d35426c` — reviewed activation operator, locks, accurate
  receipts and forced config reload.
- `d3e1379` — checkpoint pin restoration during code rollback.

Store branch `codex/dark-jeans-release-readiness`:

- `fdef2c9` — v1.9.3 candidate metadata, narrow policy and contract/security tests.
- `f41e207` — deterministic authoritative-clock expiry fixture (frozen package).

Later evidence/documentation commits do not alter the deployed platform image or
the frozen store package. All branches were pushed without force or Actions.
