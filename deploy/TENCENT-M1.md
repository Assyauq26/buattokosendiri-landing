# Operasi platform M1 pada Tencent

> Historical runbook. The old IP and hostname below describe the November
> deployment. For the authorized December recovery, use
> [TENCENT-NEW-VPS.md](TENCENT-NEW-VPS.md); do not deploy to the expired old VPS.

Target operator adalah ubuntu@43.173.41.24 dengan alias bts-tencent-m1 dan
host key ED25519 yang diverifikasi. VPS yang sama masih melayani Hubify melalui
proxy Docker single-store-proxy-1 pada 80/443. Platform menggunakan proyek Compose
btos-platform, database dan jaringan tersendiri, serta 127.0.0.1:8088. Jangan
menjalankan installer seller pada Tencent platform atau Helipod.

## Rilis dan pemeriksaan

1. Build lokal dengan npm ci dan npm run build. Uji database disposable.
2. Tempatkan checkout Git dari SHA yang ditinjau di
   /opt/btos-platform/releases/<SHA>. Verifikasi remote asal dan SHA, lalu
   jalankan sudo bash deploy/activate-platform.sh <SHA> dari checkout tersebut.
3. Cek curl -fsS http://127.0.0.1:8088/api/platform/health. Pemeriksaan DB
   sukses berbeda dari konfigurasi OTP dan persetujuan rilis.
4. Untuk UI dari workstation, jalankan
   ssh -N -L 8088:127.0.0.1:8088 bts-tencent-m1.
   Buka http://127.0.0.1:8088/ untuk melihat halaman. Uji cookie Secure melalui
   HTTPS dengan nama produksi, bukan browser HTTP pada tunnel.
5. Periksa docker logs btos-platform-app-1, docker stats --no-stream, free -m,
   dan df -h /. Pastikan endpoint Hubify /api/v1/ready tetap sehat.

Konfigurasi platform berada di /etc/btos-platform. Isi RESEND_API_KEY di runtime.env lewat editor sudo pada server.
OTP seller memakai pengirim tetap Buattokosendiri <otp@buattokosendiri.web.id>. Jangan menyalin secret melalui chat
atau ke Git. Buat ulang container app untuk menerapkan env. Daftar rilis
pilot-releases.json berisi array {repository,version,sha,approved}. Masukkan
hanya tag semver rilis publik yang disetujui, commit penuh yang cocok, dan
approved=true. Array kosong menutup bootstrap dan pairing dengan aman. Biarkan
approved-releases.json lama kosong agar rollback ke versi sebelum pembatasan
pilot tidak membuka installer. Gunakan SELLER_PILOT_ONLY=0 untuk membuka
registrasi dan pairing bagi semua akun dengan email terverifikasi. Mode
SELLER_PILOT_ONLY=1 membatasi OTP, sesi, dan pairing ke INSTALLER_TEST_EMAILS.
Uji pengiriman OTP ke kotak masuk berizin serta instalasi pada VPS disposable
yang kosong dan domain uji berizin sebelum rilis dibuka ke seller.

## Backup dan rollback

Aktivasi menyimpan snapshot konfigurasi serta pg_dump platform yang sudah
ada ke /var/backups/btos-platform, hanya dapat dibaca root. Buat backup rutin
ke lokasi terlindungi. Verifikasi struktur dump dengan pg_restore --list.
Snapshot hash Caddy Hubify dipakai untuk memastikan routing tidak berubah.
Untuk rollback rilis berikutnya, jalankan deploy/rollback-platform.sh dengan
path backup yang menyimpan SHA sebelumnya. Migrasi M1 bersifat aditif.
Rollback pertama cukup hentikan app platform tanpa menghapus database.
Pemulihan data perlu target database terpisah, pengujian restore, serta
keputusan operator sebelum mengganti data aktif.

## DNS dan HTTPS

Audit 5 November 2026 menemukan A staging.buattokosendiri.web.id menuju
43.173.41.24. Caddy aktif hanya mengenal Hubify, dan penyimpanan sertifikatnya
hanya memuat Hubify. File dan volume bernama staging yang dipakai deployment
Hubify dipertahankan. Periksa juga callback eksternal di akun operator.
Di DomainNesia, hapus hanya record A host staging dengan target tersebut
setelah dipastikan tidak dipakai integrasi. Verifikasi jawaban authoritative.
Jangan menghapus zona atau menyentuh @, www, dashboard maupun record email.

Cutover utama perlu persetujuan operator setelah OTP, instalasi disposable,
backup, rollback, dan pemetaan backend lama terbukti. Siapkan TLS DNS-01 dengan
sertifikat yang sah, atau rencanakan penerbitan ACME setelah DNS menunjuk Tencent.
Caddyfile.production adalah fragmen vhost. Jangan mengganti Caddyfile Hubify.
Cadangkan file routing dengan izin root. Hubungkan proxy yang ada ke jaringan
web platform saat integrasi routing diotorisasi, validasi gabungan dengan
caddy validate, reload, lalu pastikan Hubify tetap sehat. Atur TRUST_PROXY=1
hanya bersama TRUST_PROXY_IP yang persis cocok dengan alamat Caddy pada
jaringan web platform. Verifikasi alamat dan header yang ditulis ulang Caddy.
Pertahankan
bind localhost selama verifikasi. Gunakan curl --resolve dengan TLS valid
untuk menguji Host/SNI ke Tencent sebelum perubahan DNS jika sertifikat tersedia.

Setelah persetujuan, ubah A @ dari 43.173.21.197 ke 43.173.41.24. Pertahankan
CNAME www dan semua record lain. Verifikasi authoritative dan resolver publik,
HTTPS, landing, wizard, OTP, PDF, serta Hubify. Jika gagal, kembalikan A @
ke 43.173.21.197, konfirmasi Helipod tetap dapat melayani, lalu batalkan routing
platform dengan snapshot setelah perubahan DNS terpropagasi. Pertahankan backup
registrasi lama dan evaluasi konsistensi data yang ditulis selama cutover.

## Data Helipod dan aktivasi admin

Audit baca-saja menemukan tiga entri di registration.entries, dua akun di
installer.sellers, dan satu baris di installer.installations. Ada satu kelompok
email pendaftaran berulang setelah normalisasi. Entri lama menyimpan UUID,
referensi, kontak, profil toko, status, waktu, dan versi persetujuan.

Pertahankan basis data Helipod dan backup terpisah selama rollback. Jika perlu
memindahkan riwayat, ekspor snapshot konsisten dan impor ke skema arsip terpisah
dengan kunci UUID sumber. Cocokkan jumlah baris, referensi unik, kelompok email
dan timestamp sebelum mengaktifkan akses operator. Pertahankan seluruh entri
yang berbagi email. Jangan ubah entri menjadi akun M1 atau menyalin session,
kredensial agent, maupun persetujuan ke tabel autentikasi. Seller tetap
memverifikasi email melalui OTP. Rollback arsip tidak menyentuh akun M1.

Aktivasi administrator memakai password awal acak yang disimpan root-only di
VPS seller. Aktivasi sekali pakai melalui HTTPS toko adalah pekerjaan lanjutan
setelah installer dan pemulihan lokal terverifikasi.
