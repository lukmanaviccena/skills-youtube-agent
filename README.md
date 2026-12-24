# YouTube Agent untuk Muse

Sebelas skill untuk merencanakan, menulis dan mengevaluasi konten YouTube. Bahasa utama Indonesia. Pemeriksa judul, hook, filler dan bab juga mengenali bahasa Inggris. Skor hanya untuk membandingkan draf, bukan ramalan views atau CTR.

| Skill | Hasil |
|---|---|
| `yt_audit` | Prioritas perbaikan berdasarkan data kanal |
| `yt_plan` | Kalender sesuai waktu produksi |
| `yt_script` | Lima pembukaan, dua finalis dan naskah siap baca |
| `yt_package` | Pasangan judul dan teks thumbnail |
| `yt_seo` | Deskripsi, kata kunci, kredit dan tag |
| `yt_comment` | Draf balasan dan komentar yang perlu ditinjau |
| `yt_edit` | Usulan potong dari transkrip, bukan perubahan media |
| `yt_chapters` | Draf bab bertimestamp |
| `yt_shorts` | Kandidat klip dan arahan framing |
| `yt_retention` | Analisis CSV Studio dan kutipan di titik penurunan |
| `yt_viral` | Peringkat video terhadap median sampel per kanal |

## Instalasi dan verifikasi

Gunakan installer `muse-love` tahap 6b setelah revisi paket ini masuk daftar versi installer. Untuk menguji salinan lokal sebelum publikasi, jalankan dari root repo ini di Muse. Gunakan folder kosong atau instalasi yang belum memiliki skill `yt_*`. Jika sudah ada, uji di folder sementara dahulu. Jangan menimpa perubahan pengguna.

```bash
set -eu
K="$HOME/workspace/custom-skills"
python3 check.py
mkdir -p "$K"
for src in skills/yt_*; do
  dst="$K/${src##*/}"
  if [ -e "$dst" ] || [ -L "$dst" ]; then echo "Sudah ada: $dst" >&2; exit 1; fi
done
cp -R skills/yt_* "$K/"
python3 check.py "$K"
```

Contoh perintah di SKILL.md memakai Python CORE di ~/workspace/production-video/python-venv/bin/python. Dari root repo, uji dengan `python check.py` atau berikan folder custom-skills sebagai argumen untuk menguji instalasi.

Pasang seluruh paket bersama. `yt_chapters` dan `yt_retention` membaca parser `yt_edit`. `yt_viral` memakai klasifikasi `yt_script`. Muse menemukan skill melalui `muse.skill_search` dengan `include_in_prompt: false`. Semua helper memakai Python 3.10+ standar. Tidak perlu GPU, token, server atau instalasi paket untuk data lokal.

## Pemakaian

Contoh permintaan Muse: “Gunakan yt_retention untuk menilai CSV terlampir. Kolom pertama dalam detik, video 40 detik. Cocokkan penurunan dengan transkrip dan sarankan satu perubahan pada pembukaan.”

Jalankan perintah dari folder project yang berisi data. Cari opsi dengan `--help`. Gunakan `--json` untuk meneruskan hasil ke tahap lain.

- Transkrip: SRT, VTT, JSON `segments`, `words` atau array. Waktu dalam detik. Entri bisa berupa `[kata, awal, akhir]`, `start/end/text`, `start/end/word`, `t0/t1/word`, `s/e/w` atau `t/e/x`. Gunakan segmen untuk memeriksa pengulangan kalimat. Jika hanya ada rekaman, baca `skills/yt_edit/SKILL.md` untuk Faster Whisper Tiny lokal melalui `motion_graphics_explainer/speech.py`.
- Retensi: ekspor dua kolom posisi dan retensi dalam persen. Tentukan `--axis seconds` atau `--axis percent` jika header ambigu. Untuk sumbu persen tambahkan `--duration` dalam detik agar waktu bisa dicocokkan dengan transkrip.
- Video pembanding: minimal empat judul berbeda per kanal dengan angka views. Contoh entri: `{"channel":"Kanal A","title":"Judul video","views":1200,"url":"..."}`. Berikan sebagai array. Mode online opsional hanya untuk metadata publik dengan izin dan yt-dlp yang sudah tersedia. Tanpa jaringan, berikan ekspor lokal.
- Gaya kanal: dengan izin, isi salinan `skills/yt_script/templates/voice.md` di `~/workspace/production-video/assets/voice.md`. Jangan menyimpan transkrip pribadi ke repo. Profil bersifat opsional, bukan model suara.

Simpan pekerjaan di `~/workspace/production-video/projects/<slug>/` dan hasil akhir di `~/workspace/your_files/<slug>/`. Paket ini tidak mengunggah, menjadwalkan atau memoderasi konten.

## Pemeriksaan sebelum rekaman

Pisahkan judul, thumbnail dan komentar. Periksa kecepatan narasi dengan [format adegan](skills/yt_script/SKILL.md) dan `python -B skills/yt_script/pacing.py adegan.json --wpm 150 --json`. Periksa nomor adegan di review meski total durasi cukup. Jalankan `python -B check.py` untuk uji offline ketujuh helper.

Pemberitahuan lisensi asli: [MIT](skills/yt_script/NOTICE.txt).
