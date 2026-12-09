# Naskah Kisah Nicol (seri baru, mulai Eps. 1 — t872u/t873u)

Satu file per episode: `knNN.json` (`kn01.json` = Kisah Nicol Eps. 1). Push ke `main` repo ini; jadwal/rantai
memproduksi episode pertama yang belum punya master di release `nicol-queue`, lalu tayang 19:00 WITA (Short 19:30).
Eps. 1 lama Komplek Diamond (dihapus pemilik) dan draf lama nd02 **tidak** dihitung.

```json
{
  "episode_id": "kn01",
  "title": "Judul episode (tanpa nomor; sistem menambah ' | Kisah Nicol Eps. 1')",
  "description": "1-3 kalimat sinopsis untuk YouTube",
  "short_title": "opsional: judul Short (default dirotasi per episode)",
  "tags": ["opsional"],
  "next_caption": "BERSAMBUNG • ...",
  "status": "ready",
  "scenes": [
    {
      "render_staging": {"set": "pos_ronda", "caption": "PAGI DI GERBANG KOMPLEK", "cast": ["Nicol", "Udin"]},
      "dialogue": [
        {"character": "Udin", "text": "Bang, order pertama nih!", "direction": "Semangat.", "expr": "happy"},
        {"character": "Nicol", "text": "Santai, Din. Gue siap."}
      ]
    }
  ]
}
```

- `cast`: 1-3 tokoh berbeda per adegan, nama/ID dari roster bersama (`kikiehhh/drama-shared` → `cast/roster.json`);
  setiap pembicara harus ada di `cast`. ID roster selalu menang atas nama tampilan (mis. `nicol`, bukan cadangan `niko`).
- `set`: ID tempat yang dikenal renderer bayu-projek (`drama_auto/config.json` `sets_enabled`, mis. `ruang_tamu`,
  `pos_ronda`, `polres_skck`, `rental_ps`, `bengkel_mobil`, `rs_lobi` ...).
- `status`: `draft` / `hold` = dilewati; lainnya diproduksi.
