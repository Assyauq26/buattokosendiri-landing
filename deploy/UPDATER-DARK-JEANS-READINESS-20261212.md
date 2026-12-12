# BUATTOKOSENDIRI — UPDATER & DARK JEANS v1.9.3 READINESS

Status: **READY FOR UI REVIEW**. This is not approval for stable publication,
tenant-wide distribution or public registration/provisioning.

## Production

Platform https://buattokosendiri.web.id and Hubify https://hubify.web.id are healthy
over validated HTTPS on VPS `43.173.1.205`. All five containers are running;
both applications and both PostgreSQL16 databases are healthy, with zero restarts.
The Caddy container has no configured Docker healthcheck, but routing/HTTPS work.
No production app image, routing file or existing live environment was replaced.

Exact deployed platform SHA: `cd687e61bf61193ef04030b5f3edcaecc0263fc0`.
Exact live Hubify source: `70de20dff37b90819392b0681c6677b6e82120f4` (metadata v1.9.2).
Frozen candidate: `0eafb82da8f39d9429425f95b67f992a35d5e1d1` (v1.9.3).
Operations/test/documentation branch heads are newer than deployed application
SHAs; that does not mean these applications were redeployed.

OTP remains configured and the owner already verified actual email/login. No
additional test email was sent during this phase. Two historical identities, one
account linked using its original UUID and one archived DRAFT installation remain
intact. No substitute seller account, new tenant or installation was created.
Registration/provisioning remain one-recipient pilot only, pinned to official
v1.9.2 SHA `d9baa765fb59572b2f51917a02a52b1fe30aa506`.

## Signer and catalog

The original Ed25519 private key `btos-release-202611` was not found in authorized
accessible sources. It was not reconstructed or replaced with an untrusted key.
The owner's explicit manual-root recovery alternative was implemented and tested.

New ID: `btos-release-202612-recovery`.
Public PEM SHA256: `f033bc1069d767a95d4ac6e5eabeb2f4b1b7eb99114aeb8e6f5c15b6759b53e0`.
Private key is root-owned mode0600 under `/etc/btos-release-signing`, outside web
application mounts, Git and release artifacts. The old public key is retained.

Hubify's original inventory had no catalog/policy sequence, releases or jobs.
The root helper backed up trust/config and a consistent SQLite snapshot, bound
the operation to installation/origin/machine and original trust SHA, then added
the new public root. No database, identity or updater state was overwritten.
Root apply/idempotency/rollback was first rehearsed with a real disposable SQLite
floor; rollback retained the floor. Historical tenants require their exact prior
signed catalog matching the stored floor/digest, preserving entries/revocations;
separate policy history fails closed pending its own reviewed recovery.

`/api/platform/store-releases` now returns HTTP200 with an authenticated **empty**
catalog. The actual installed Hubify updater accepted it. Old-only trust and
forged signatures were rejected. Sequence advanced normally to 3 at final audit,
with a two-day expiry and six-hour refresh timer. Refresh preserves authenticated
history and revocations; it never invents a release approval. Both legacy and new
trust/sequence checks remain enforced.

Only the platform app was recreated to add its reviewed read-only public catalog
mount, using the exact existing image. Backup and health-failure rollback were
prepared. The signing key is mounted only in a short-lived isolated signing
container with no network, never in the web service. The overlay is retained by
the existing deployment/rollback operator. Hubify was not recreated.

Other old-only tenants, including fresh approved v1.9.2 pilot installs, must
undergo separately authenticated root recovery before using this new signer.
They correctly reject it otherwise. No global trust bypass or automatic root
replacement was introduced. Future approved v1.9.3 installer bundles contain
both public roots. Unknown/inaccessible old VPSs were not modified.

## Candidate and tests

Frozen archive: `store-v1.9.3-candidate-recovery.tar.gz` (14,815,622 bytes).
SHA256: `1193b79cdddc86742d54957fdd63a79993b7ca4c3bc6ec08254dfb5be2a8b295`.
Local path:
`C:/Users/HYPE AI/.codex/worktrees/dark-jeans-readiness/buattokoonline/output/readiness/`.
All 1,096 file digests verified. All 35 migrations, Prisma schema and dependencies
are identical to official v1.9.2. Actual Hubify ledger/installed metadata also
accepted extraction into a scratch directory without database mutation.

Prior Linux Node22 build/typecheck/lint (zero errors, 46 existing warnings) and
104 unit files with 786 passes / 2 skips remain applicable: UI/runtime source and
dependencies were unchanged by the new trust/operations work. This phase ran:

- Five real Ed25519 trust-recovery security tests; 34 updater security/failure tests.
- Root apply/idempotency/rollback rehearsal preserving SQLite sequence state.
- Three catalog publisher/verifier tests, including immutable history and races.
- Authenticated encryption roundtrip, tampering, wrong-key and truncation tests.
- Public HTTP/HTTPS/health checks, with private-source paths returning404.
- Actual installed updater verification of the recovered feed and negative proofs.
- Real disposable Controller/Engine v1.9.2 -> candidate v1.9.3 upgrade, including
  backup/scratch restore, migration, proxy fence, activation and app rollback.

The isolated upgrade used official baseline source
`d9baa765fb59572b2f51917a02a52b1fe30aa506`, fresh PostgreSQL16 and synthetic data.
It preserved whole-row fingerprints in 14 tables, product media, runtime config,
and every migration ledger digest. Product, buyer, order, stock/reservation,
voucher, decoration/footer, payment/bank and shipping data survived upgrade and
application rollback/reapplication. No production database/env/media was cloned.

Unpublished artifact/catalog transport was local and test-signed; exact expected
URL/size/digest and all production package/signature checks remained real.
Linux Node22 images were built separately and source-verified before reuse by
the actual engine. Lab HTTP health does not claim to test public ACME/DNS/TLS.
The guard initially rejected coexistence under the available memory budget;
temporary512MiB swap allowed the lab without disabling that guard. It was removed
afterward and lab containers stopped; the original1.9GiB swap remains.

No Playwright, browser automation, screenshots, GitHub Actions or PR workflow was
run. UI approval belongs to the owner. Dark Jeans is an optional theme; Classic,
Immersive Fashion, promo/voucher and footer functionality remain in the candidate.

## Backup and rollback

New complete authenticated AES256-GCM backup:
`/var/backups/btos-encrypted/20261212T052051Z.tar.gz.aesgcm`.
Ciphertext SHA256: `968c8b26b1621de9859372e4f9e73f01e6ab8b4e0a9eb7d8a969999a562b9783`.
It includes both DB dumps, media, application encryption/configuration keys,
signing key, public release metadata, operator/configuration/proxy data, legacy
recovery data and a consistent authoritative updater SQLite snapshot (floor3).
AES master key is kept separately under root-only custody.

Authenticated decryption and all internal file digests passed; both databases
were actually restored on a network-isolated temporary PostgreSQL16 container.
Counts remained 1 account / 2 historical identities / 1 original UUID link /
1 DRAFT record. SQLite integrity was `ok`. Production DBs were not restored.

Daily backup timer now invokes the encrypted implementation. Old root-only
legacy snapshots were preserved, not deleted or falsely relabelled as encrypted.
The latest encrypted archive is also off-host at:
`C:/Users/HYPE AI/.codex/private/btos-recovery-20261212/production-final-052051.tar.gz.aesgcm`.
Its checksum matches. The AES master is separately protected with Windows
CurrentUser DPAPI in that private directory; a roundtrip was verified. Transfer
plaintext key files were removed. This custody depends on the current Windows
profile and is not automatic daily off-host replication.

Application rollback was executed in the synthetic lab with unchanged data.
Production image/code rollback operators and checkpoints remain available; no
production rollback or destructive database downgrade was executed. Trust
rollback restores only the prior root file and retains current updater floors.
Never restore an older SQLite snapshot as a shortcut around replay protection.

## Version control and owner gates

Store branch `codex/updater-trust-recovery`:
`e933f80` root recovery, `0eafb82` additive public root/frozen package,
`a4fa7f2` disposable upgrade proof, followed by review documentation.

Platform branch `codex/updater-signer-readiness`:
`560d5a4` isolated publisher, `ec95747` complete encrypted backups/refresh,
`0195998` actual encrypted restore validation, `c52182d` guarded catalog
activation/rollback, followed by this operational report. All pushed without force.
No v1.9.3 stable tag/release or catalog entry was published.

Owner: review desktop/mobile hero, categories, New Arrival, promo modes and linked
vouchers, footer, theme switching, product/variant, cart and checkout in Hubify.
The store repository's `docs/dark-jeans-v193-ui-review.md` contains the checklist.
After explicit approval, publish the exact frozen source/bytes, then approve one
authorized tenant pilot before broad rollout. Public registration/provisioning
remain separate approval gates. No additional VPS is required for this completed
container lab, as requested by the owner.

Evidence: `UPDATER-READINESS-20261212.json` plus store
`docs/assets/updater-readiness/{candidate-integrity,upgrade-result}.json`.
