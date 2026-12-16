import sys
import os
import json
import urllib.request
import urllib.error

# Varian Espanso yang lewat 9Router (bukan langsung ke Gemini).
# Keuntungan: pakai combo "utama" (fallback 5 provider gratis) dan tidak memakai
# kuota Gemini-mu sendiri.
#
# CARA PASANG (sekali saja):
# 1. Isi API key 9Router lewat environment variable (JANGAN tulis key di file ini,
#    JANGAN kirim key lewat chat). Ambil dari dashboard 9Router > Endpoint & Key:
#      setx NINE_ROUTER_API_KEY "isi-dengan-Default-Key-9Router"
#    Lalu restart Espanso supaya env var terbaca.
# 2. Di base.yml (atau file trigger tambahan), arahkan trigger ke script ini.
#
# PRASYARAT tiap kali dipakai: Tailscale di laptop nyala dan VM Instabox sedang
# bangun (tidak pause). Kalau 9Router tidak terjangkau, script mengembalikan teks
# asli apa adanya — tidak menempel pesan error ke dokumen.
#
# v2.1 (2026-12-16): aturan baru di mode en/ar/id — keterangan dalam kurung
# harus tetap menempel pada kata yang sama (kasus "(lelaki)" yang sempat pindah
# dari "kamu" ke "saya").

# Alihkan stderr ke tempat sampah agar warning library tidak ikut tertempel.
# Kalau sedang troubleshooting, ganti baris ini sementara dengan: pass
sys.stderr = open(os.devnull, 'w')

import tkinter as tk  # Library bawaan Python untuk membaca clipboard

ROUTER_URL = "http://100.121.113.81:20129/v1/chat/completions"  # Lewat proxy :20129 (perbaikan stream)
TIMEOUT_SECS = 45       # Batas tunggu per percobaan; combo paling lambat ~17 detik
MAX_TOKENS = 4096       # Jatah token jawaban; naikkan kalau teks yang diterjemahkan/diperbaiki panjang

# Mode yang butuh ketelitian tinggi memakai temperature rendah (0.3),
# mode yang butuh keluwesan bahasa memakai 0.7.
LOW_TEMP_MODES = {"fix", "en", "ar", "id", "formal", "short", "bullets", "sum"}


def get_clipboard_text():
    root = tk.Tk()
    root.withdraw()  # Sembunyikan jendela utama tkinter
    try:
        return root.clipboard_get().strip()
    except Exception:
        return ""
    finally:
        root.destroy()


def call_router(api_key, model, system_instruction, prompt, temperature):
    """Satu request non-streaming ke 9Router. Mengembalikan teks jawaban ('' kalau kosong)."""
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_instruction},
            {"role": "user", "content": prompt},
        ],
        "max_tokens": MAX_TOKENS,
        "temperature": temperature,
        "stream": False,
    }
    req = urllib.request.Request(
        ROUTER_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + api_key,
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT_SECS) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    choices = data.get("choices") or []
    if not choices:
        return ""
    message = choices[0].get("message") or {}
    return (message.get("content") or "").strip()


def system_instruction_for(mode):
    """Instruksi sistem per mode. Semua meminta hasil saja, tanpa basa-basi."""
    if mode == "fix":
        return (
            "Anda adalah asisten koreksi teks otomatis. Perbaiki semua kesalahan ejaan, typo, tanda baca, dan struktur kalimat pada teks berikut agar menjadi rapi dan profesional. JANGAN mengubah makna asli teks. Berikan HASIL AKHIRNYA SAJA secara instan tanpa basa-basi atau penjelasan apa pun."
        )
    if mode == "en":
        return (
            "Anda adalah penerjemah profesional. Terjemahkan teks berikut ke dalam Bahasa Inggris formal (Formal English) yang natural dan profesional. Jika ada keterangan dalam kurung yang menempel pada sebuah kata (misalnya jenis kelamin, usia, atau peran), keterangan itu harus tetap menempel pada kata yang sama dalam hasil terjemahan — jangan dipindah ke kata lain dan jangan dihilangkan. Berikan HASIL TERJEMAHANNYA SAJA secara langsung tanpa basa-basi atau penjelasan."
        )
    if mode == "ar":
        return (
            "Anda adalah penerjemah profesional. Terjemahkan teks berikut ke dalam Bahasa Arab yang natural dan profesional. Jika ada keterangan dalam kurung yang menempel pada sebuah kata (misalnya jenis kelamin, usia, atau peran), keterangan itu harus tetap menempel pada kata yang sama dalam hasil terjemahan — jangan dipindah ke kata lain dan jangan dihilangkan. Berikan HASIL TERJEMAHANNYA SAJA secara langsung tanpa basa-basi atau penjelasan."
        )
    if mode == "id":
        return (
            "Anda adalah penerjemah profesional. Terjemahkan teks berikut ke dalam Bahasa Indonesia yang natural dan profesional, apa pun bahasa sumbernya (Inggris, Arab, atau bahasa lain). Deteksi bahasa sumbernya secara otomatis. Jika ada keterangan dalam kurung yang menempel pada sebuah kata (misalnya jenis kelamin, usia, atau peran), keterangan itu harus tetap menempel pada kata yang sama dalam hasil terjemahan — jangan dipindah ke kata lain dan jangan dihilangkan. Berikan HASIL TERJEMAHANNYA SAJA secara langsung tanpa basa-basi atau penjelasan."
        )
    if mode == "sum":
        return (
            "Anda adalah asisten peringkas teks. Ringkas teks berikut menjadi poin-poin inti saja, singkat dan padat, tanpa mengubah makna. Berikan HASIL RINGKASANNYA SAJA tanpa basa-basi atau penjelasan."
        )
    if mode == "explain":
        return (
            "Anda adalah pengajar yang sabar. Jelaskan isi teks berikut dengan bahasa sederhana yang mudah dipahami orang awam, seolah menjelaskan ke teman. Berikan PENJELASANNYA SAJA tanpa basa-basi atau pembuka."
        )
    if mode == "formal":
        return (
            "Anda adalah editor bahasa profesional. Tulis ulang teks berikut menjadi formal dan profesional, cocok untuk lamaran kerja atau email resmi. Perbaiki struktur kalimat dan pilihan kata, JANGAN mengubah makna. Berikan HASIL AKHIRNYA SAJA tanpa basa-basi atau penjelasan."
        )
    if mode == "reply":
        return (
            "Anda adalah asisten komunikasi profesional. Berdasarkan poin-poin di teks berikut, buatkan draf balasan email atau chat yang sopan dan profesional. Berikan DRAF BALASANNYA SAJA tanpa basa-basi atau penjelasan."
        )
    if mode == "short":
        return (
            "Anda adalah editor teks. Perpendek teks berikut tanpa menghilangkan informasi pentingnya. Berikan HASIL AKHIRNYA SAJA tanpa basa-basi atau penjelasan."
        )
    if mode == "expand":
        return (
            "Anda adalah asisten penulis. Perpanjang dan jelaskan teks berikut dengan lebih detail, tambahkan penjelasan yang relevan tanpa mengubah makna aslinya. Berikan HASIL AKHIRNYA SAJA tanpa basa-basi atau penjelasan."
        )
    if mode == "code":
        return (
            "Anda adalah pengajar pemrograman. Jelaskan kode atau script berikut dengan bahasa sederhana: apa fungsinya secara keseluruhan, lalu apa peran bagian-bagian pentingnya. Berikan PENJELASANNYA SAJA tanpa basa-basi atau pembuka."
        )
    if mode == "bullets":
        return (
            "Anda adalah asisten perapian teks. Ubah teks berikut menjadi daftar poin-poin (bullet points) yang rapi, satu gagasan per poin. Berikan DAFTAR POINNYA SAJA tanpa basa-basi atau penjelasan."
        )
    return (
        "Anda adalah asisten text expander. Jawab langsung pada inti permintaan user secara instan tanpa basa-basi seperti 'Tentu, ini hasilnya:', penjelasan, atau tanda kutip pembuka."
    )


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

    # Membaca mode dari argumen Espanso (default ke 'general' jika tidak ada)
    mode = sys.argv[1] if len(sys.argv) > 1 else "general"

    prompt = get_clipboard_text()
    if not prompt:
        # Clipboard kosong: jangan tempel apa pun, jangan tempel pesan error.
        sys.stdout.write("")
        return

    system_instruction = system_instruction_for(mode)
    temperature = 0.3 if mode in LOW_TEMP_MODES else 0.7

    api_key = os.environ.get("NINE_ROUTER_API_KEY", "")
    if not api_key:
        # Key belum diisi: kembalikan teks asli, jangan tempel pesan error ke dokumen.
        sys.stdout.write(prompt)
        return

    # Percobaan 1: combo "utama" (fallback 5 provider).
    try:
        result = call_router(api_key, "utama", system_instruction, prompt, temperature)
    except Exception:
        result = ""

    # Percobaan 2 (kalau percobaan 1 kosong/error): model Gemini langsung, tanpa combo.
    # Ini menangani kasus yang sama seperti Test Orbit kemarin: model pertama combo
    # kadang mengembalikan konten kosong untuk prompt tertentu.
    if not result:
        try:
            result = call_router(api_key, "gemini/gemini-3-flash-preview", system_instruction, prompt, temperature)
        except Exception:
            result = ""

    # Kalau dua-duanya gagal: kembalikan teks asli, jangan tempel pesan error.
    sys.stdout.write(result if result else prompt)


if __name__ == "__main__":
    main()
