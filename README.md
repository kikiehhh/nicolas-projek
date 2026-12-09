# nicolas-projek — Kisah Nicol (Komplek Diamond) → YouTube Pararel Story

Dipindah dari `kikiehhh/fb-auto-poster` (9 Des 2026, t859u). Tayang di **Pararel Story** (channel yang sama dengan
Bayu, playlist "Kisah Nicol"). **t872u/t873u:** penomoran mulai lagi dari **Eps. 1** memakai naskah arc 1-2 baru
(`home/episodes/knNN.json`, format di `home/episodes/README.md`). Eps. 1 lama yang dihapus pemilik tidak dihitung dan
tidak pernah diunggah ulang; draf privat lama nd02 dibiarkan apa adanya.

## Jadwal Pararel Story (t871u) — satu episode baru per serial per hari

| WITA | UTC | Isi | Repo |
|---|---|---|---|
| 06:00 | 22:00 (hari sebelumnya) | episode Bayu baru | bayu-projek |
| 06:30 | 22:30 (hari sebelumnya) | Short episode Bayu itu | bayu-projek |
| **19:00** | **11:00** | **episode Nicol baru** | **repo ini** |
| **19:30** | **11:30** | **Short episode Nicol itu** (momen paling hidup, vertikal, judul bervariasi, link ke episode penuh) | **repo ini** |

Cron `Nicol_yt.yml`: 13:00 WITA unggah privat + `publishAt` 19:00 (episode) & 19:30 (Short); 19:00 dan 19:30 cek slot
(catch-up sampai 19:40, lewat itu pindah ke 19:00 besok); produksi 16:45 & 22:45 WITA + rantai. Episode yang selesai
duluan ditahan di release `nicol-queue` (maks 3) dan baru tayang di slotnya.

Anti dobel posting: tiap video membawa penanda `[Kisah Nicol: knNN]` / `[Kisah Nicol: knNN-short]` di deskripsi; channel
dicek dulu sebelum unggah, dan `yt_guard` (branch `guard-state`) menolak duplikat & batas harian. Judul
`<judul> | Kisah Nicol Eps. N`, thumbnail khas seri (pita hijau toska "KISAH NICOL" + "EPS. N"), beda dari gaya Bayu.

## 4 job
1. **Plan** — status tiap episode di YouTube + antrean → `produce` (episode berikut yang belum punya master) & `publish`.
2. **Naskah & Suara** — suara per tokoh dari checkpoint (yang sudah jadi tidak diulang), log `nicol suara k/N`.
3. **Render & Fisika + QA produser** — render penuh sekali jalan + QA, master ke `nicol-queue`.
4. **Publikasi** — unggah privat + `publishAt`, thumbnail, playlist, Short.
- **Drive review** (job terpisah, `continue-on-error`) → `Loki Review / Komplek Diamond (Home)`.
- **Rantai**: render sukses → langsung memicu produksi episode berikutnya. `satpam.yml` tiap 10 menit mengulang run macet/gagal.

Saklar: variabel repo `REPO_ACTIVE=1`. Renderer + cast bersama: repo publik `kikiehhh/bayu-projek` (ref
`vars.NICOL_RENDERER_REF`, default `main`); cast induk di `kikiehhh/drama-shared`.

## Kunci API
Pool utama Gemini: `GEMINI_API_KEY_7`, `_8` (+ `_10`, `_11`) — `NICOL_TTS_KEYS` / `DRAMA_KEY_POOL`; kunci lain = cadangan,
rotasi model + cooldown otomatis. Bayu: 2, 3, 6 (+4, 5). Rosa: `GEMINI_API_KEY`, 9 (+12, 1).

## Secrets
Ada: `GEMINI_API_KEY`, `_2`, `_3`, `_6`, `_7`, `_8`, `_9`, `GROQ_API_KEY`, `OPENROUTER_API_KEY`, `YT_CLIENT_ID`,
`YT_CLIENT_SECRET`, `YT_HORROR_REFRESH_TOKEN` (Pararel Story). Belum: `LOKI_GDRIVE_CLIENT_ID/SECRET/REFRESH_TOKEN`
(salinan Drive review), opsional `GEMINI_API_KEY_10`, `_11`.
