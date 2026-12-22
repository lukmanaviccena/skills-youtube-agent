# Skill YouTube untuk Muse

Sebelas skill riset dan penulisan konten YouTube. Semuanya lokal, tanpa API key, tanpa layanan
berbayar, tanpa mengunggah apa pun. Skill hanya menulis; unggahan tetap dilakukan pengguna.

| Skill | Isi |
|---|---|
| `yt_audit` | Audit channel: kemasan, konsistensi, 15 detik pertama, apa yang harus diperbaiki dulu. |
| `yt_chapters` | Bab video dari transkrip, divalidasi dengan aturan YouTube. |
| `yt_comment` | Draf balasan komentar sesuai suara pembuat, diurutkan mana yang layak dijawab. |
| `yt_edit` | Daftar keputusan edit dari transkrip: diam, pengisi, ulangan, dengan timecode. |
| `yt_package` | Judul dan thumbnail sebagai satu pasangan, dicek pemotongan, duplikasi, kesamaran. |
| `yt_plan` | Rencana unggah seminggu atau sebulan sesuai kapasitas nyata. |
| `yt_retention` | Baca ekspor retensi YouTube Studio: di detik mana penonton pergi. |
| `yt_script` | Naskah lengkap dari ide mentah: 21 formula hook, diskor, lalu naskah utuh. |
| `yt_seo` | Deskripsi, tag, dan teks pencarian untuk kueri yang benar-benar diketik orang. |
| `yt_shorts` | Shorts yang tersembunyi di video panjang, dengan kalimat pertama baru. |
| `yt_viral` | Cari yang benar-benar berhasil di niche, diurutkan dari seberapa jauh melampaui channel-nya. |

## Pasang di Muse

Salin setiap folder skill beserta `skill.yaml`-nya ke `~/workspace/custom-skills/`:

```bash
set -euo pipefail
K="$HOME/workspace/custom-skills"
mkdir -p "$K"
cp -R skills/yt_audit skills/yt_chapters skills/yt_comment skills/yt_edit skills/yt_package \
      skills/yt_plan skills/yt_retention skills/yt_script skills/yt_seo skills/yt_shorts \
      skills/yt_viral "$K/"
```

Cari tiap skill dengan `muse.skill_search`. Semua adapter memakai `include_in_prompt: false`, jadi
dipanggil lewat pencarian atau saat pengguna menyebutnya.

Skrip pendamping memakai Python 3 standar (tanpa paket tambahan) dan berada di folder skill
masing-masing. Panggil dengan path absolut, misalnya
`python3 ~/workspace/custom-skills/yt_chapters/chapters.py transkrip.srt --target 8`.

## Profil suara

Enam skill membaca profil suara di `~/workspace/production-video/assets/voice.md`. Kalau belum ada,
salin `templates/voice.md` ke sana dan isi. Tanpa profil itu, skill meminta tiga video pengguna lalu
menyimpulkan suaranya sendiri.

## Batasan

- Tanpa jaringan, tanpa API, tanpa konektor. Tidak ada data yang dikirim keluar.
- Hasil kerja ditaruh di `~/workspace/production-video/projects/<slug>/` bila menyangkut produksi
  video; berkas teks boleh di `~/workspace/your_files/<slug>/`.
- Jangan menerbitkan atau menjadwalkan unggahan tanpa izin pengguna.

Lisensi perangkat lunak: lihat `LICENSE`.
