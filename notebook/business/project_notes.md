# Project Notes: Talent Finder berbasis Publikasi

Catatan ringkas untuk menyusun presentasi. Isinya: bisnisnya ngapain, tujuannya, asumsinya, dan hasil utamanya. Semua angka diambil dari notebook di folder ini. Semua nilai uang dalam USD.

Kelompok: Zikri Nurzani (23526010) dan M Nabil Fadhlurrahman (23526013), mata kuliah Data Mining IF5141.

## 1. Bisnisnya ngapain

Talent Finder adalah layanan untuk mencari dan menilai talenta riset computer science dari rekam jejak publikasinya di DBLP.

Idenya sederhana: CV hanya berisi klaim, sedangkan publikasi adalah bukti. Paper sudah lolos peer review, punya venue, tahun, dan rekan penulis, dan semuanya terbuka.

Cara kerjanya (prototipe sudah ada di `notebook/app.py`):
1. Pengguna menulis keahlian yang dicari, misalnya "multi-agent llm orchestration".
2. Sistem mencari paper yang maknanya paling mirip (embedding MiniLM atas 194.421 paper 2024-2025).
3. Penulis paper itu diberi Fit Score dari kemiripan topik, jumlah paper relevan, dan rank venue.
4. Hasilnya shortlist kandidat beserta bukti papernya, jejaring co-author, dan draf pesan outreach.

Layanan ini berlaku untuk semua topik riset CS. AI dipakai sebagai contoh utama karena pertumbuhannya paling cepat, tapi bukan satu-satunya.

### Pelanggan dan cara dapat uangnya

- **B2B perusahaan yang hiring.** Mencari pakar untuk direkrut. Bayar langganan per kursi, ditambah fee kalau ada kandidat yang direkrut (placement).
- **B2B vendor (agensi rekrutmen).** Memakai platform sebagai alat kerja untuk klien mereka. Bayar lisensi per kursi.
- **B2C peneliti dan pencari kerja.** Profil otomatis dari publikasi, gratis. Sebagian upgrade ke premium untuk rekomendasi lowongan dan insight karier.

Bentuknya marketplace dua sisi: peneliti di sisi pasokan, perusahaan dan agensi di sisi permintaan. Skema lengkap, BMC, dan value proposition canvas ada di `model_bisnis.md`.

## 2. Tujuan

Tujuan tugasnya: menunjukkan bahwa hasil data mining atas DBLP bisa dijadikan bisnis, dan menghitung nilainya dalam uang.

Pertanyaan yang dijawab:
1. Seberapa besar peluangnya? Bagaimana arah riset dan lowongan kerja ke depan?
2. Seberapa bagus model pencarian kita dibanding cara biasa?
3. Berapa revenue yang bisa dihasilkan model bisnis ini, dan kapan balik modal?
4. Apakah model pencarian sepadan dengan biayanya (cost-benefit)?
5. Seberapa sehat bisnisnya, dan apa risiko terbesarnya?

## 3. Data yang dipakai

- **DBLP 2015-2025**: 2.004.019 record paper konferensi (data raw kelompok).
- **Data 194k**: 194.421 paper 2024-2025 dengan rank venue dan embedding (dipakai `app.py`).
- **Lowongan kerja AS**: JOLTS sektor Information (BLS lewat FRED) dan Indeed Hiring Lab (indeks lowongan per sektor, porsi lowongan AI).
- **Gaji dan jumlah pekerja AS**: BLS OEWS Mei 2025 untuk 8 profesi komputer.

Data eksternal diunduh 13 Desember 2026. Data lowongan dan gaji hanya AS karena itu yang terbuka.

## 4. Asumsi

Dari 22 asumsi di model revenue, 19 adalah tebakan kami, 2 dari sumber luar, dan 1 dari data. Ini perlu disebut jelas saat presentasi.

### Dari data
- Gaji kandidat: 135.015 USD per tahun (nilai tengah gaji median 8 profesi, BLS).
- Uplift model pencarian: 1,40 kali dibanding kata kunci (notebook 02). Ini bukan bagian dari 22 asumsi, tapi masukan dari data.

### Dari sumber luar (kisaran kasar, sebagian besar blog vendor)
- Fee placement: 20% gaji tahun pertama (kisaran agensi 15-25%).
- Langganan: 170 USD per kursi per bulan (setara LinkedIn Recruiter Lite).

### Tebakan kami (belum divalidasi)

Pelanggan, per tahun:
- Perusahaan: 40 calon baru, konversi 25%, retensi 70%.
- Vendor: 15 calon baru, konversi 30%, retensi 80%.
- B2C: 2.000 pengguna gratis baru, konversi ke premium 3%, retensi 60%.

Produk dan harga:
- 5 kursi per vendor.
- Premium B2C 10 USD per bulan.
- 3 lowongan pakar per perusahaan per tahun.
- Peluang satu lowongan terisi lewat kita 4% kalau hanya pakai kata kunci. Dengan model jadi 5,6% (4% x 1,40).

Biaya:
- Biaya tetap 156.000 USD per tahun (tim 150.000 + infrastruktur 6.000).
- Pemasaran 1.000 USD per calon B2B dan 3 USD per pengguna baru B2C.
- Model pencarian: 20.000 USD di awal, 10.000 USD per tahun untuk merawat.
- Discount rate 10%.

### Asumsi cara menghitung
- Pelanggan dimodelkan sebagai rantai Markov 3 status: Calon, Aktif, Berhenti. Perpindahan dihitung per tahun.
- Peluang pindah status sama untuk semua pelanggan di satu segmen dan tidak berubah tiap tahun.
- Pelanggan yang berhenti tidak kembali. Jumlah calon baru sama tiap tahun.
- Uplift 1,40 dari evaluasi offline dianggap langsung menaikkan peluang lowongan terisi.
- Manfaat model hanya dihitung dari tambahan fee placement.
- Horizon 5 tahun (2027-2031), tanpa pajak.

## 5. Hasil utama

### Pasar dan proyeksi (notebook 01)
- Paper CS tumbuh 2,7% per tahun. Paling cepat AI (18,6%), lalu keamanan (8,2%) dan robotika (6,8%). Jaringan, hardware, dan rekayasa perangkat lunak datar.
- Porsi paper AI naik dari 6,7% (2015) ke 24,6% (2024).
- Lowongan teknologi AS turun sejak 2022: indeks software development dari 195,81 ke 65,05 (2025).
- Porsi lowongan yang menyebut AI naik dari 1,74% (2019) ke 5,99% (2026). Proyeksi 2030: median 6,8% (rentang 90%: 2,9 sampai 15,1).
- Porsi paper AI searah dengan porsi lowongan AI (korelasi 0,65, hanya 7 titik). Jumlah paper total tidak berkorelasi dengan jumlah lowongan (0,22).
- Ukuran pasar AS: TAM sekitar 21,9 miliar USD dan SAM sekitar 2,3 miliar USD per tahun.

### Kualitas model pencarian (notebook 02)
- Uji: judul paper 2025 sebagai kebutuhan, cari di paper 2024, jawaban benar = penulisnya.
- App menemukan penulis yang benar di 10 besar pada 13,10% kueri. Kata kunci 9,35%. Tanpa pencarian 0,40%.
- Jadi app 1,40 kali lebih baik dari kata kunci.

### Revenue dan performa bisnis (notebook 03)
- Per pelanggan aktif per tahun: perusahaan 6.580 USD, vendor 10.200 USD, B2C premium 120 USD. Satu placement bernilai 27.003 USD.
- Hitungan statis: revenue 118.900 USD (2027) naik ke 353.367 USD (2031). Biaya 227.000 USD per tahun.
- Balik modal di tahun ke-5. NPV 5 tahun 37.340 USD.
- Sumber revenue 5 tahun: lisensi vendor 41,9%, fee placement 36,6%, langganan perusahaan 16,4%, premium B2C 5,1%.
- MCMC untuk uplift: median 1,40, rentang 90% dari 1,20 sampai 1,62.
- Simulasi acak 5.000 kali: peluang NPV positif 60,3%. Di 28,3% simulasi belum balik modal dalam 5 tahun.
- LTV / CAC: perusahaan 5,5, vendor 15,3, B2C 3,0.
- Cost-benefit model: manfaat 96.319 USD, biaya 57.908 USD, rasio 1,66. Tanpa model NPV bisnisnya -1.071 USD.
- Tiga skenario NPV: pesimis -453.934 USD, dasar 37.340 USD, optimis 798.859 USD.

### Kesimpulan
- Per pelanggan bisnis ini sehat, tapi secara keseluruhan masih tipis karena biaya tetap besar dibanding jumlah pelanggan di awal.
- Uangnya dari B2B. B2C lebih berguna untuk mengisi dan memperbarui data kandidat.
- Model pencarian layak dibangun dan justru yang membuat NPV jadi positif.
- Risiko terbesar: apakah tebakan konversi, retensi, dan peluang lowongan terisi itu benar.

## 6. Keterbatasan yang perlu disebut

- Sebagian besar asumsi bisnis belum divalidasi ke calon pelanggan.
- Persona di design thinking belum dari wawancara.
- Data lowongan dan gaji hanya AS.
- Topik paper dari kata kunci judul, hanya mencakup 34,6% paper. Dipakai untuk tren, bukan jumlah mutlak.
- Deret waktunya pendek (7 sampai 10 titik) dan data 2025 belum lengkap.
- Uplift model dari evaluasi offline, bukan dari rekrutmen sungguhan.
- Layanan ini memprofilkan orang sungguhan, jadi ada isu data pribadi (UU PDP) dan bias ke venue besar.

## 7. Peta file dan grafik yang bisa dipakai di slide

- `model_bisnis.md`: latar belakang, design thinking, skema layanan (diagram), value proposition canvas, BMC, risiko, sumber.
- `01_pasar_dan_proyeksi.ipynb`: grafik paper per topik, indeks lowongan dan porsi lowongan AI, porsi AI di paper vs lowongan, proyeksi 2030 dengan rentang.
- `02_evaluasi_model.ipynb`: tabel hit@10 empat cara pencarian.
- `03_simulasi_revenue.ipynb`: tabel asumsi, graf gambaran besar platform dan aliran uang, diagram alur langkah demi langkah untuk perusahaan, vendor, dan B2C (bagian 2), graf rantai Markov pelanggan, grafik revenue vs biaya, sebaran uplift dari MCMC, sebaran NPV, tabel LTV/CAC, tabel tiga skenario.
- `../app.py`: prototipe aplikasinya.
- `../../docs/notes-talent-finder-app.md`: catatan teknis tentang app dan datanya.

Glosarium istilah ada di awal tiap notebook dan di `model_bisnis.md`.

## 8. Yang belum dikerjakan

- Proyeksi jumlah pekerjaan per profesi ke depan (rencananya dari proyeksi resmi BLS).
- Validasi asumsi lewat wawancara recruiter dan peneliti.
