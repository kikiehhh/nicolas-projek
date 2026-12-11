# nicolas-projek — Kisah Nicol (YouTube Pararel Story)

**Repo ini = STATE seri Kisah Nicol. Mesinnya = [bayu-projek](https://github.com/kikiehhh/bayu-projek).**
Setiap run, workflow mengambil kode bayu-projek (`vars.NICOL_ENGINE_REF`, default `main`) lalu
`nicol_tools/overlay_engine.sh` menaruhnya di atas checkout ini. Jadi Kisah Nicol memakai pipeline yang SAMA dengan
Bayu Vlog: naskah → suara (bank suara dulu, Gemini, cadangan Edge) → render & fisika → satpam, QA produser,
ekspresi sesuai situasi (drama_expr / cek senyum), gerbang lari antar-set (drama_run_gate, t874u), hook cek properti
(t875u), peninjau visual (verdict lari = peringatan saja, issue #39) → Short otomatis → publikasi dengan publishAt.

## Isi repo (hanya milik seri Nicol)
| path | isi |
|---|---|
| `drama_auto/config.json` | panel kontrol: merek (`series`, `branding`), jadwal, kunci, `enabled`, `start_after`, `auto_write=false` |
| `drama_auto/episodes/epNN.json` | naskah Kisah Nicol (Eps. 1 = ep01). Ditulis pemilik/Loki, bukan LLM otomatis |
| `drama_auto/meta/`, `published.json` | metadata YouTube & catatan unggah seri ini (terpisah dari Bayu → tidak ada dobel posting) |
| `drama_assets/v3/audio/` | suara baris Kisah Nicol (append-only, tidak pernah dihapus) |
| `nicol_tools/` | overlay mesin + simpan state (hanya path di atas yang di-commit) |
| release `nicol-queue` | episode jadi yang menunggu slot |

Cast, sifat, tampilan, tempat dan **registri suara bersama** (`cast/voices.json`) datang dari
[drama-shared](https://github.com/kikiehhh/drama-shared) lewat `tools/sync_shared.sh`, sama seperti bayu-projek —
Udin, Nicol, Bayu dll. bersuara sama di kedua seri.

## Jadwal harian Pararel Story (t871u)
| WITA | apa | repo |
|---|---|---|
| 06:00 | episode Bayu Vlog | bayu-projek |
| 06:30 | Short Bayu (dipotong dari episode pagi itu, link ke episode) | bayu-projek |
| **19:00** | **episode Kisah Nicol** | nicolas-projek |
| **19:30** | **Short Kisah Nicol** (momen hook terbaik, vertikal, judul beda, link ke episode) | nicolas-projek |

Cron (UTC): `0 6` 14:00 unggah privat + publishAt 19:00 · `0 11` slot 19:00 · `30 11` Short 19:30 · `50 11` & `30 13`
catch-up · `30 9` 17:30 & `30 15` 23:30 produksi. Satu episode + satu Short per hari, diproduksi duluan dan ditahan.
Satpam (`satpam.yml`, tiap 10 menit) menghidupkan rantai produksi; tidak pernah mengunggah.

## Aturan seri

* **Musik latar wajib.** Mulai Eps. 3, musik latar wajib mengikuti situasi tiap adegan. Isi `score_mood` sesuai emosi utama, misalnya comedy untuk kelucuan, tense untuk ketegangan, action untuk kejar-kejaran, sad untuk kesedihan, romantic untuk momen romantis dan chill untuk suasana santai. Gunakan musik yang diizinkan, haluskan pergantian suasana dan turunkan volume saat dialog atau suara batin Nicol.
* Saat review, dengarkan hasil akhir lewat speaker HP. Pastikan musik terdengar, perpindahan suasana sesuai aksi, dan ucapan tetap jelas.
* Penomoran mulai lagi dari **Eps. 1** (t872u). Eps. 1 lama (dihapus pemilik) dan draf nd02 lama
  (https://youtu.be/6vrd8FbDebw, privat) tidak dihitung dan tidak pernah disentuh.
* **Eps. 1 tayang setelah Bayu ep21 (arc rumah sakit) tayang** — `start_after` di config; gerbang hilang sendiri
  setelah Nicol pernah tayang.
* Kanon: Nicol selalu naik **motor ojol** (`matic_ojol_polos`), tidak pernah mobil; maks. 2 orang per motor.
* Semua film selucu mungkin (timing komedi, arahan suara ekspresif), ekspresi tetap sesuai situasi.
* Judul `<judul> | Kisah Nicol Eps. N`, thumbnail lencana teal "KISAH NICOL EPS. N" dengan Nicol sebagai host
  (Bayu: lencana kuning "BAYU VLOG EPS. N").

## Menyalakan
`drama_auto/config.json` → `"enabled": true` (cutover). Uji tanpa produksi: Actions → Kisah Nicol → Run workflow,
`mode=plan` atau `mode=chaintest`. Secret yang dipakai: YT_CLIENT_ID, YT_CLIENT_SECRET, YT_HORROR_REFRESH_TOKEN
(Pararel Story), GEMINI_API_KEY_7/8 (+10/11 opsional), LOKI_GDRIVE_* (salinan Drive, tidak memblokir), CHAIN_PAT (opsional).
