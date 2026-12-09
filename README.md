# nicolas-projek — Komplek Diamond / Kisah Nicol

Dipindah dari `kikiehhh/fb-auto-poster` (`home/` + `Nicol_yt.yml`) pada 9 Des 2026 (t859u). Tayang di
YouTube **Pararel Story** (playlist "Kisah Nicol"), sama seperti sebelumnya.

## Alur `Nicol_yt.yml` (4 job)
1. **Plan** — muat manifest (`HOME_MANIFEST_JSON`), buka checkpoint terenkripsi, cek status Eps. 2 di YouTube
   (`release.py --status`: none / draft / scheduled / public) dan apakah master sudah ada.
2. **Naskah & Suara** — hanya bila belum ada draf & master. Lanjut dari checkpoint (WAV yang sudah jadi tidak
   diulang), log progres `Nicol suara k/N`. Belum lengkap = progres disimpan, jadwal berikutnya melanjutkan.
3. **Render & Fisika + QA produser** — render penuh sekali jalan + QA geometri/visual, master disimpan ke
   checkpoint dan artifact.
4. **Publikasi** — Eps. 1 + Short (idempoten), Eps. 2 diunggah privat mulai 13.00 WITA lalu dijadwalkan tayang
   18.00 WITA (`publishAt`). Pencarian video di kanal mencegah unggah ganda.
- **Salin ke Drive review** — job terpisah `continue-on-error`, ke `Loki Review / Komplek Diamond (Home)`
  (`1qvejD4wh1gm0Kwic16IP3kVfqqShzHYi`). Gagal = peringatan saja, tidak memblokir apa pun.

Jadwal (cron asli): 05.27, 13.00, 13.30, 16.27, 18.00, 19.27, 22.27 WITA. `satpam.yml` tiap 10 menit: run macet
>200 menit dibatalkan & diulang, run gagal dicoba lagi (maks 3x/3 jam). Mode retry-only, jadi satpam tidak
memicu produksi baru sendiri.

**Saklar:** variabel repo `REPO_ACTIVE=1` menyalakan jadwal & satpam (cutover anti dobel posting).

## Renderer & cast bersama
Renderer + cast (roster, sifat, suara, tempat) diambil dari repo publik `kikiehhh/bayu-projek` pada commit
`747eb6eb` (pin yang sama seperti dulu). Cast induk untuk Nicol & Bayu ada di `kikiehhh/drama-shared`;
naikkan pin bila ingin memakai cast terbaru. Crossover tetap jalan karena keduanya memakai cast yang sama.
`yt_guard` mencatat ke branch `guard-state` repo ini (riwayat lama ikut disalin).

## Kunci API
Pool utama Gemini TTS: `GEMINI_API_KEY_7`, `_8` (+ `_10`, `_11` bila ditambah), lewat `NICOL_TTS_KEYS`.
Kunci lain yang ada = cadangan otomatis. Bayu: 2, 3, 6 (+4, 5). Rosa (rahasiadunia): `GEMINI_API_KEY`, 9 (+12, 1).

## Secrets
Sudah disalin: `GEMINI_API_KEY`, `_2`, `_3`, `_6`, `_7`, `_8`, `_9`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`,
`YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_HORROR_REFRESH_TOKEN`, `HOME_MANIFEST_JSON` + variabel `HOME_*`.
Belum ada: `LOKI_GDRIVE_CLIENT_ID`, `LOKI_GDRIVE_CLIENT_SECRET`, `LOKI_GDRIVE_REFRESH_TOKEN` (salinan Drive review &
progres Drive), opsional `GEMINI_API_KEY_10`, `_11`.
