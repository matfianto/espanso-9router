# Mencetak tanggal hari ini dengan nama bulan Bahasa Indonesia,
# contoh: 17 Desember 2026.
#
# Dipakai oleh trigger :tgl di base.yml. Alasannya: variabel `date` bawaan
# Espanso memakai locale Windows — kalau locale Windows berbahasa Inggris,
# %B menghasilkan "December", bukan "Desember". Script ini menulis nama
# bulan secara eksplisit, jadi hasilnya selalu Bahasa Indonesia apa pun
# locale Windows-nya. Tidak butuh internet dan tidak butuh API key.

import datetime

BULAN = [
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
]

hari_ini = datetime.date.today()
print(f"{hari_ini.day:02d} {BULAN[hari_ini.month - 1]} {hari_ini.year}")
