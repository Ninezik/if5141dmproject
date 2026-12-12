# Catatan: app talent finder (notebook/app.py)

Ditambahkan Zikri ke main pada 12 Desember 2026 dalam dua commit:

- `6969de3` menambahkan dataset dblp_194k menggunakan Git LFS
- `11a1621` menambahkan app.py dan dependensi streamlit

App ini adalah aplikasi Streamlit ("DBLP Talent & Headhunter Finder") untuk mencari pakar computer science dari judul publikasi mereka. Pengguna mengetik keahlian yang dicari, lalu app mengembalikan daftar kandidat beserta skor, portofolio, dan draf pesan outreach.

## Dataset

`.gitattributes` membuat semua file `*.parquet` dan `*.pt` di repo disimpan lewat Git LFS. Untuk mengambil isinya: `git lfs install && git lfs pull`.

`data/dblp_194k_title.parquet` (32 MB):

- 194.421 paper, hanya 2024 (93.902) dan 2025 (100.519). Ini sekitar 47% dari 413.962 record inproceedings 2024-2025 di data raw kita
- 691 venue, 373.922 author unik, rata-rata 4,52 author per paper
- kolom: key, mdate, authors, title, year, venue, source, rank, average_rating, text_input
- setiap paper sudah digabung dengan ranking konferensi CORE. Kolom rank selalu terisi: A* 59.333, A 33.986, B 40.310, C 42.372, sisanya label seperti National, TBR, Multiconference, Unranked
- sumber ranking: ICORE2026 untuk 169.617 paper (87,2%), sisanya dari daftar CORE lama (2008-2023) dan ERA2010
- average_rating bernilai N/A untuk 108.257 paper dan tidak dipakai app
- text_input berformat `Title: ... | Venue: ...`, dan ini teks yang di-embed (dicek di notebook/business/02: 175 dari 175 teks kembar punya embedding identik)
- nama venue sudah dinormalisasi seperti di 01 (neurips, cvpr), tapi nama author masih huruf asli (`Tim Oates 0001`), tidak di-lowercase seperti di 01
- venue terbanyak: neurips 10.317, aaai 6.352, icassp 5.986, iclr 5.978, icml 5.867, cvpr 5.586
- ada 292 judul duplikat

`data/dblp_194k_minilm_emb.pt` (299 MB): embedding judul dengan model all-MiniLM-L6-v2. Ukuran filenya pas dengan 194.421 x 384 float32.

## Cara kerja app

1. Prompt di-encode dengan MiniLM, lalu dihitung cosine similarity terhadap semua 194.421 judul.
2. Ambil 80 paper teratas (nilai tetap, tidak bisa diubah dari UI). Paper dengan kemiripan di bawah threshold dibuang (slider 40-75%, default 52%).
3. Setiap paper dipecah per author. Peran ditentukan dari urutan nama: author pertama atau tunggal = "Hands-on Builder", author terakhir = "Principal / Tech Lead", di tengah = "Core Contributor". Sidebar bisa memfilter per peran.
4. Dikelompokkan per author, lalu dihitung Fit Score:
   - topic match = kemiripan tertinggi dari paper author itu
   - bonus volume: +0,04 per paper relevan tambahan, maksimal +0,12
   - bonus kebaruan: +0,03 kalau paper terbaru tahun 2024 atau lebih baru
   - bonus rank venue: A* +0,03, A +0,02, B +0,01
   - Fit Score = topic match + semua bonus, maksimal 0,99
5. Urutan kandidat: Fit Score, topic match, jumlah paper, tahun terbaru, lalu peran (last author didahulukan). Yang ditampilkan 5-25 kandidat (slider, default 10).

Tampilan: tiga metrik ringkasan, tombol unduh shortlist CSV, dan satu kartu per kandidat berisi level, rank venue, jumlah paper relevan, tahun aktif, karya andalan, 3 co-author teratas sebagai jejaring referral, link pencarian LinkedIn dan Google Scholar, serta expander berisi sampai 5 paper relevan dan draf pesan outreach.

## Dependensi

Ditambahkan `sentence-transformers`, `streamlit`, dan `torch`, ditambah 73 paket turunan di uv.lock (transformers, huggingface-hub, dan paket CUDA nvidia khusus Linux). Saat pertama dijalankan, model MiniLM diunduh dari Hugging Face kalau belum ada di cache.

Cara menjalankan, setelah path diperbaiki dan data LFS diambil: `uv run streamlit run notebook/app.py`.

## Yang perlu dibereskan

- Path dataset masih ditulis mati ke laptop Windows (`D:\lpdp\berkas itb\...`, app.py baris 12-13), jadi belum jalan di laptop lain. Sebaiknya pakai path relatif dari lokasi app.py.
- Belum ada kode di repo yang membuat subset 194k, menggabungkan ranking CORE, dan menghasilkan embedding. Hasilnya belum bisa direproduksi, padahal spec (bagian F poin 4) meminta setiap hasil bisa direproduksi.
- Bonus kebaruan tidak membedakan apa pun: semua data 2024-2025, jadi setiap kandidat selalu dapat +0,03.
- Filter `only_recent` (>= 2023) juga tidak menyaring apa pun di data ini. Checkbox-nya sudah dikomentari, tapi pesan "nonaktifkan filter tahun" masih muncul saat kandidat kosong.
- Variabel `top_venue` dan `bonus_pts` dihitung tapi tidak dipakai.
- Peran dari urutan author hanya pendekatan. Di sebagian bidang CS (misalnya teori) urutan author alfabetis.
- App berdiri sendiri, belum memakai hasil frequent itemset, association rules, atau community dari notebook 02-04.
- README utama belum menyebut app.py dan cara menjalankannya.
