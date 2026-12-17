# Espanso + 9Router — Asisten AI di Mana Saja (Windows)

Setup **Espanso portable** dengan 13 trigger AI, 3 snippet biasa, dan 1 trigger bantuan (`:help`), yang bekerja di aplikasi apa saja di Windows: ketik trigger, teks yang sedang diseleksi langsung diolah AI dan diganti di tempat.

AI-nya bukan lewat satu layanan saja — semua request dikirim ke **[9Router](https://github.com/9router/9router)** (self-hosted, OpenAI-compatible) yang di dalamnya sudah diatur combo *"utama"* berisi **5 provider gratis dengan fallback otomatis**: Groq → Gemini → OpenRouter → HowToFix → Token Harbor. Kalau provider pertama mengembalikan jawaban kosong atau error, combo otomatis mencoba provider berikutnya. Kalau combo gagal total, script mencoba model Gemini langsung sebagai cadangan terakhir.

> Dibuat dan dipakai sehari-hari di laptop Windows. Setup ini awalnya memakai API Gemini langsung, lalu dipindah ke 9Router supaya ada fallback 5 provider dan tidak memakai kuota Gemini pribadi.

---

## Daftar trigger

### AI — seleksi teks dulu, lalu ketik trigger di tempat tujuan

| Trigger | Fungsi |
|---|---|
| `:ai` | Jawab / kerjakan apa pun isi clipboard (mode general) |
| `:fix` | Perbaiki typo, ejaan, tanda baca, struktur kalimat |
| `:en` | Terjemahkan ke Bahasa Inggris formal |
| `:ar` | Terjemahkan ke Bahasa Arab |
| `:id` | Terjemahkan dari bahasa apa pun ke Bahasa Indonesia (deteksi otomatis) |
| `:sum` | Ringkas jadi poin-poin inti |
| `:explain` | Jelaskan dengan bahasa sederhana |
| `:formal` | Tulis ulang jadi formal dan profesional (lamaran kerja, email resmi) |
| `:reply` | Buatkan draf balasan email/chat yang sopan dan profesional |
| `:short` | Perpendek teks tanpa menghilangkan info penting |
| `:expand` | Perpanjang dan jelaskan lebih detail |
| `:code` | Jelaskan kode/script: fungsinya dan peran bagian-bagiannya |
| `:bullets` | Ubah jadi daftar poin-poin yang rapi |

### Snippet biasa — langsung ketik, tanpa seleksi

| Trigger | Hasil |
|---|---|
| `:em1` | Alamat email utama |
| `:em2` | Alamat email kedua |
| `:tgl` | Tanggal hari ini dalam format Indonesia (mis. `16 Desember 2026`) |
| `:help` | Tampilkan seluruh daftar trigger beserta fungsinya |

> **Catatan privasi:** `:em1` dan `:em2` di repo ini berisi alamat email pemilik repo. Kalau kamu fork repo ini, ganti dulu dengan emailmu sendiri di `.espanso/match/base.yml`.

---

## Cara kerja

```
Ketik :id  →  Espanso menjalankan nine_router_expand.py dengan argumen "id"
           →  Script membaca teks dari clipboard
           →  Script mengirim teks + instruksi sistem mode "id" ke 9Router
                 http://<IP-Tailscale-VM>:20129/v1/chat/completions
           →  9Router combo "utama": Groq → Gemini → OpenRouter → HowToFix → Token Harbor
                 (fallback otomatis kalau jawaban kosong/error)
           →  Kalau combo gagal total: coba langsung gemini/gemini-3-flash-preview
           →  Hasilnya ditempel menggantikan teks yang diseleksi
```

Peran masing-masing file:

- **`.espanso/match/base.yml`** — semua 17 trigger. File ini hanya mendefinisikan *trigger apa menjalankan script dengan argumen apa*. Espanso otomatis memuat semua file YAML di folder `match/`, jadi file ini satu-satunya file match yang dipakai (selain paket emoji).
- **`.espanso/match/nine_router_expand.py`** — otak dari semua trigger AI. Di dalamnya ada fungsi `system_instruction_for(mode)` yang mengubah kode mode pendek (`id`, `en`, `sum`, ...) menjadi instruksi sistem lengkap yang dikirim ke AI. Juga berisi logika request ke 9Router, timeout, dan fallback.
- **`.espanso/match/packages/all-emojis/`** — paket emoji bawaan Espanso (trigger `:nama_emoji:`).
- **`.espanso/config/default.yml`** — konfigurasi global Espanso (bawaan, belum diubah).
- **`START_ESPANSO.bat`** — menjalankan Espanso (`start espansod.exe launcher`).

### Temperature per mode

Mode yang butuh ketelitian memakai temperature **0.3**: `fix`, `en`, `ar`, `id`, `formal`, `short`, `bullets`, `sum`. Mode yang butuh keluwesan bahasa memakai **0.7**: `general`, `explain`, `reply`, `expand`, `code`.

### Aturan khusus di prompt terjemahan

Instruksi `:en`, `:ar`, dan `:id` berisi aturan tambahan: *keterangan dalam kurung yang menempel pada sebuah kata (misalnya jenis kelamin, usia, atau peran) harus tetap menempel pada kata yang sama dalam hasil terjemahan — jangan dipindah ke kata lain dan jangan dihilangkan.* Aturan ini ditambahkan setelah kasus nyata: kalimat "Saya dan kamu (lelaki) pergi ke pasar..." sempat diterjemahkan menjadi "You and I (male)..." — keterangan "(male)" yang semula milik "kamu" berpindah ke "saya". Setelah aturan ditambahkan, kalimat yang sama diuji 3 kali dan ketiganya benar ("You (male) and I..." / "I and you (male)...").

### Perilaku kalau gagal

Sengaja dibuat aman: kalau request gagal (VM mati, Tailscale putus, key belum diisi, timeout 45 detik), script **mengembalikan teks asli apa adanya** — tidak ada pesan error yang tertempel ke dokumen. Kalau teks tidak berubah setelah trigger, berarti request gagal; periksa Tailscale dan status VM.

Hasil AI **menimpa clipboard** — simpan dulu teks aslinya kalau masih dibutuhkan, atau tekan `Ctrl+Z` setelah penempelan.

---

## Prasyarat

1. **Windows 10/11** dan **Espanso portable** (unduh dari [espanso.org](https://espanso.org) — file `espansod.exe` dan kawan-kawan tidak ikut di repo ini, unduh sendiri lalu letakkan di folder yang sama dengan `START_ESPANSO.bat`).
2. **Python 3.12** — script memakai `tkinter` (bawaan Python) untuk membaca clipboard.
3. **9Router** yang sudah berjalan dan bisa dijangkau dari laptop ini — di setup aslinya 9Router berjalan di Docker di sebuah VM (port `20129` adalah proxy perbaikan SSE yang menambahkan `data: [DONE]` di akhir stream; endpoint yang dipakai script: `http://<IP>:20129/v1/chat/completions`).
4. **API key 9Router** — ambil dari dashboard 9Router → *Endpoint & Key* (Default Key).
5. **Tailscale menyala** di laptop dan VM tempat 9Router berjalan sedang bangun (tidak pause).

---

## Cara pasang

1. Clone repo ini, lalu letakkan isinya di folder Espanso portable-mu (mis. `Espanso-Win-Portable-x86_64\espanso-portable\`).
2. Isi API key 9Router lewat environment variable (sekali saja, **jangan tulis key di file mana pun**):
   ```bat
   setx NINE_ROUTER_API_KEY "isi-dengan-Default-Key-9Router"
   ```
   Lalu restart Espanso supaya environment variable terbaca.
3. Sesuaikan dua path di `.espanso/match/base.yml` dengan komputermu:
   - path ke `python.exe` (di repo ini: `C:/Users/Asus/.pyenv/pyenv-win/versions/3.12.0/python.exe`)
   - path ke `nine_router_expand.py`
4. Jalankan `START_ESPANSO.bat` — ikon Espanso muncul di tray.
5. Tes cepat: ketik `:tgl` di Notepad — harus muncul tanggal hari ini.

## Cara pakai

1. Seleksi teks di aplikasi apa saja, lalu `Ctrl+C`.
2. Klik tempat tujuan penempelan.
3. Ketik trigger, misalnya `:id`.
4. Tunggu (biasanya 2–5 detik, sampai ~20 detik kalau fallback). Jangan copy hal lain di antaranya — isi clipboard adalah teks yang dibaca script.

---

## Struktur repo

```
.
├── START_ESPANSO.bat                 # Menjalankan Espanso
├── README.txt                        # Keterangan bawaan Espanso portable
└── .espanso/
    ├── config/
    │   └── default.yml               # Konfigurasi global Espanso (bawaan)
    └── match/
        ├── base.yml                  # 17 trigger (13 AI + 3 snippet + :help)
        ├── nine_router_expand.py     # Script AI: request ke 9Router + fallback
        ├── tanggal_id.py             # Script tanggal Indonesia untuk :tgl
        └── packages/
            └── all-emojis/           # Paket emoji bawaan Espanso
```

Yang **tidak** ikut di repo: binary Espanso portable (`espansod.exe`, DLL), file runtime (`.espanso-runtime/`, log, lock file), dan cache Python (`__pycache__`).

---

## Troubleshooting

| Gejala | Kemungkinan penyebab |
|---|---|
| Trigger tetap tertulis, tidak terjadi apa-apa | Espanso tidak jalan — jalankan `START_ESPANSO.bat` |
| Teks kembali tidak berubah | Request gagal — cek Tailscale nyala, VM 9Router bangun, Espanso sudah di-restart setelah `setx` |
| Hasilnya bahasa campur / aneh | Coba lagi sekali — model AI kadang tidak konsisten pada kalimat yang sama |
| Error `python program not found` di log | Path `python.exe` di `base.yml` salah — sesuaikan dengan lokasi Python di komputermu |

Log Espanso ada di `.espanso-runtime/espanso.log` (di folder portable, bukan di repo).

---

## Catatan keamanan

- **Tidak ada API key, password, atau token di repo ini.** Key 9Router hanya lewat environment variable `NINE_ROUTER_API_KEY`.
- Jangan kirim API key lewat chat atau menuliskannya di file yang ikut ter-commit.
- Ganti `:em1` dan `:em2` dengan emailmu sendiri sebelum memakai atau membagikan repo ini.
