# Model Bisnis: Talent Finder berbasis Publikasi

Layanan untuk mencari dan menilai talenta riset computer science dari rekam jejak publikasinya di DBLP. Prototipenya sudah ada di `notebook/app.py`.

Angka di dokumen ini diambil dari tiga notebook di folder ini:
- `01_pasar_dan_proyeksi.ipynb` untuk data paper, lowongan, dan proyeksi
- `02_evaluasi_model.ipynb` untuk kualitas model pencarian
- `03_simulasi_revenue.ipynb` untuk revenue dan cost-benefit

Semua nilai uang dalam USD. Data pasar kerja yang dipakai hanya Amerika Serikat.

## Glosarium

Bisnis:
- **B2B**: pelanggan berupa perusahaan. Di sini ada dua: perusahaan yang merekrut, dan vendor.
- **B2C**: pelanggan perorangan, yaitu peneliti atau pencari kerja.
- **Vendor**: agensi rekrutmen atau headhunter yang memakai platform kita sebagai alat kerja.
- **Placement**: satu kandidat yang berhasil direkrut lewat kita.
- **Fee placement**: bayaran untuk tiap placement, dihitung sebagai porsi gaji tahun pertama kandidat.
- **Kursi**: satu akun pengguna di sisi B2B. Langganan dibayar per kursi.
- **Freemium**: layanan dasar gratis, fitur tambahan berbayar (premium).
- **Marketplace dua sisi**: platform yang mempertemukan dua kelompok, di sini talenta dan pemberi kerja.
- **Shortlist**: daftar pendek kandidat yang paling cocok untuk satu kebutuhan.
- **Outreach**: pesan pertama ke kandidat yang belum melamar.
- **Fit Score**: skor kecocokan kandidat di `app.py`, dari kemiripan topik ditambah bonus jumlah paper dan rank venue.

Kerangka:
- **Business Model Canvas (BMC)**: satu halaman berisi 9 bagian yang menjelaskan cara bisnis membuat dan menjual nilai.
- **Value Proposition Canvas (VPC)**: mencocokkan kebutuhan pelanggan dengan apa yang ditawarkan produk.
- **Jobs, pains, gains**: di VPC, hal yang ingin diselesaikan pelanggan, hal yang menyulitkannya, dan hasil yang ia harapkan.
- **Pain relievers, gain creators**: di VPC, cara produk mengurangi kesulitan dan menambah manfaat untuk pelanggan.
- **Design thinking**: cara merancang solusi mulai dari memahami pengguna. Tahapnya empathize, define, ideate, prototype, test.
- **Persona**: tokoh rekaan yang mewakili satu jenis pengguna.

Angka:
- **TAM / SAM**: ukuran seluruh pasar / bagian pasar yang relevan untuk layanan kita.
- **Uplift**: berapa kali lebih baik model pencarian kita dibanding pencarian kata kunci.
- **NPV**: jumlah semua arus kas 5 tahun dalam nilai sekarang. Kalau positif, bisnisnya menambah nilai.
- **Balik modal**: saat kas kumulatif berubah dari negatif ke positif.
- **LTV / CAC**: total revenue dari satu pelanggan selama berlangganan, dibagi biaya mendapatkannya.
- **Konversi dan retensi**: porsi calon yang jadi pelanggan berbayar, dan porsi pelanggan yang lanjut di tahun berikutnya.

Istilah metode (rantai Markov, MCMC, Monte Carlo, posterior) dijelaskan di awal notebook 01 dan 03.

## 1. Latar belakang: kenapa layanan ini menarik

**Riset terus tumbuh, jadi stok talenta terus bertambah.**
- Paper konferensi CS tumbuh sekitar 2,7% per tahun (2015-2024).
- Yang paling cepat AI & machine learning (18,6% per tahun, 4,89 kali dalam 9 tahun), lalu keamanan & privasi (8,2%) dan robotika (6,8%).
- Di 2024-2025 ada 689.104 author aktif di DBLP.

**Pasar kerja teknologi mengecil, tapi yang dicari makin spesifik.**
- Indeks lowongan software development di Indeed turun dari 195,81 (2022) ke 65,05 (2025).
- Porsi lowongan yang menyebut AI justru naik dari 1,74% (2019) ke 5,99% (2026).
- Arah topik riset searah dengan keahlian yang dicari (korelasi 0,65). Jumlah lowongan total tidak (0,22).

**CV hanya klaim, publikasi adalah bukti.**
- Paper sudah melewati peer review, punya venue, tahun, dan rekan penulis. Semua bisa dicek.
- Datanya terbuka. DBLP berlisensi CC0, jadi boleh dipakai untuk tujuan komersial.

**Nilai uangnya besar.**
- Gaji median 8 profesi komputer yang kami petakan ada di antara 104.000 dan 161.740 USD per tahun.
- Fee agensi rekrutmen umumnya 15-25% dari gaji tahun pertama. Satu placement bernilai puluhan ribu USD.
- Perkiraan ukuran pasar di AS: TAM sekitar 21,9 miliar USD dan SAM sekitar 2,3 miliar USD per tahun.

**AI adalah contoh pemakaian yang paling kuat, tapi bukan satu-satunya.** Layanan ini berlaku untuk semua topik riset. Keamanan dan robotika juga tumbuh, dan topik yang datar seperti jaringan atau hardware tetap punya pasar kerja sendiri.

## 2. Design thinking

Persona di bawah ini masih asumsi kami. Belum ada wawancara dengan calon pengguna, jadi ini hal pertama yang perlu divalidasi.

### Empathize: siapa penggunanya

- **Rina, talent acquisition di perusahaan teknologi (B2B perusahaan).** Harus mengisi posisi research engineer. Menerima banyak lamaran, tapi sulit menilai siapa yang benar-benar ahli.
- **Budi, konsultan di agensi rekrutmen (B2B vendor).** Dibayar kalau kandidatnya diterima. Waktunya habis untuk mencari nama dan mengirim pesan yang jarang dibalas.
- **Sari, peneliti S3 yang hampir lulus (B2C).** Punya beberapa paper bagus, tapi tidak tahu perusahaan mana yang butuh keahliannya. Lowongan umum tidak melihat publikasinya.

### Define: masalahnya

- Rina butuh cara menemukan kandidat yang keahliannya terbukti, karena kata kunci di CV tidak bisa dipercaya.
- Budi butuh shortlist yang tepat dengan cepat, karena response rate pesan dingin hanya sekitar 5-10%.
- Sari butuh cara agar risetnya terlihat oleh perusahaan yang tepat.

### Ideate: ide solusi

- Pencarian semantik: cukup tulis kebutuhan keahlian, tidak perlu tahu kata kunci yang persis.
- Skor kandidat dari bukti: kemiripan topik, jumlah paper relevan, dan rank venue.
- Jejaring co-author sebagai jalur referral.
- Profil otomatis untuk peneliti, tanpa perlu menulis CV dari nol.
- Peta talenta: association rules antar konferensi (notebook 02 utama) menunjukkan tempat mencari kandidat serupa kalau pool utama sudah diperebutkan.

### Prototype

`notebook/app.py`: pencarian dengan embedding MiniLM atas 194.421 paper 2024-2025, Fit Score, shortlist CSV, dan draf pesan outreach.

### Test

- Evaluasi offline (notebook 02): app menemukan penulis yang benar di 10 besar pada 13,10% kueri, pencarian kata kunci 9,35%. Jadi 1,40 kali lebih baik.
- Yang belum: uji dengan recruiter sungguhan dan lowongan sungguhan.

## 3. Skema layanan

Layanan ini marketplace dua sisi. Peneliti mengisi sisi pasokan, perusahaan dan agensi ada di sisi permintaan.

```mermaid
flowchart LR
    D[(DBLP + ranking venue)] --> P[Platform Talent Finder]
    C[B2C: peneliti / pencari kerja] -- klaim profil, preferensi kerja --> P
    P -- rekomendasi lowongan, insight karier --> C
    C -. premium 10 USD/bulan .-> P
    P -- shortlist kandidat + bukti --> H[B2B: perusahaan yang hiring]
    H -. langganan + fee placement .-> P
    P -- akses pencarian / API --> V[B2B: vendor / agensi rekrutmen]
    V -. lisensi per kursi .-> P
    V -- kandidat --> H
```

Garis putus-putus adalah aliran uang. Versi gambar dari skema ini, ditambah alur langkah demi langkah untuk tiap pelanggan, ada di notebook 03 bagian 2.

**B2C (peneliti dan pencari kerja)**
- Gratis: profil otomatis dari publikasi, klaim profil, tanda "terbuka untuk tawaran".
- Premium (asumsi 10 USD per bulan): rekomendasi lowongan yang cocok dengan risetnya, insight tren topik dan gaji, profil yang lebih menonjol.
- Peran utamanya bukan uang. B2C membuat data kandidat lebih lengkap dan lebih baru, dan memberi tanda siapa yang memang mau dihubungi.

**B2B perusahaan yang hiring**
- Langganan pencarian (asumsi 170 USD per bulan per kursi, setara LinkedIn Recruiter Lite).
- Fee placement kalau kandidat direkrut (asumsi 20% gaji tahun pertama).

**B2B vendor (agensi rekrutmen)**
- Lisensi per kursi dengan harga yang sama, atau akses API.
- Vendor memakai platform sebagai alat kerja. Kandidatnya mereka tempatkan sendiri ke klien mereka.

## 4. Value Proposition Canvas

### Perusahaan yang hiring

Profil pelanggan:
- Jobs: mengisi posisi pakar dengan cepat, memastikan keahlian kandidat nyata.
- Pains: CV penuh kata kunci, proses seleksi lama, salah rekrut mahal, fee agensi tinggi.
- Gains: kandidat dengan bukti jelas, waktu rekrut lebih pendek, bisa menjangkau talenta global.

Value map:
- Produk: pencarian semantik, Fit Score, shortlist dengan daftar paper.
- Pain relievers: skor dari publikasi yang sudah lolos peer review, bukan dari klaim. Shortlist jadi dalam hitungan menit.
- Gain creators: jalur referral lewat co-author, peta talenta per topik, cakupan semua bidang CS.

### Vendor / agensi rekrutmen

Profil pelanggan:
- Jobs: menemukan dan menghubungi kandidat untuk banyak klien sekaligus.
- Pains: sourcing manual memakan waktu, response rate rendah, sulit menilai bidang yang sangat teknis.
- Gains: lebih banyak placement per konsultan, terlihat kredibel di depan klien.

Value map:
- Produk: kursi pencarian, ekspor shortlist CSV, draf pesan outreach, API.
- Pain relievers: tidak perlu paham detail teknis untuk menemukan pakarnya. Pesan outreach menyebut karya spesifik kandidat.
- Gain creators: peluang lowongan terisi naik (4,0% menjadi 5,6% di hitungan notebook 03).

### Peneliti / pencari kerja

Profil pelanggan:
- Jobs: mencari pekerjaan yang sesuai risetnya, memahami arah karier.
- Pains: lowongan umum tidak melihat publikasi, sulit tahu siapa yang butuh keahliannya, pasar kerja sedang sulit.
- Gains: ditemukan oleh perusahaan yang tepat, tahu topik mana yang sedang naik.

Value map:
- Produk: profil otomatis, rekomendasi lowongan, insight tren topik.
- Pain relievers: tidak perlu menulis ulang CV, keahlian langsung terbaca dari paper.
- Gain creators: tawaran yang relevan datang sendiri, data tren riset dan lowongan per topik.

## 5. Business Model Canvas

**Customer segments**
- B2B: perusahaan teknologi dan lab riset yang merekrut pakar.
- B2B: agensi rekrutmen dan headhunter.
- B2C: peneliti, mahasiswa S2/S3, dan pencari kerja dengan publikasi.

**Value propositions**
- Talenta dengan keahlian yang terbukti dari publikasi.
- Shortlist yang lebih tepat dari pencarian kata kunci (1,40 kali di evaluasi offline).
- Untuk peneliti: riset mereka terlihat oleh pemberi kerja yang tepat.

**Channels**
- Aplikasi web.
- Penjualan langsung ke tim HR dan agensi.
- Komunitas akademik: konferensi, kampus, grup alumni.

**Customer relationships**
- B2C: swalayan.
- B2B: onboarding dan dukungan akun.

**Revenue streams**
- Lisensi vendor (41,9% revenue 5 tahun di hitungan notebook 03).
- Fee placement (36,6%).
- Langganan perusahaan (16,4%).
- Premium B2C (5,1%).

**Key resources**
- Data DBLP dan ranking venue.
- Model pencarian (embedding + skor).
- Tim kecil 3-4 orang.

**Key activities**
- Memperbarui data dan embedding.
- Mengembangkan model dan aplikasi.
- Akuisisi klien B2B.

**Key partnerships**
- Agensi rekrutmen (sekaligus pelanggan).
- Kampus dan komunitas peneliti.
- Sumber data: DBLP, penyedia ranking venue.

**Cost structure**
- Tim (asumsi 150.000 USD per tahun), ini yang terbesar.
- Pemasaran untuk mendapat calon pelanggan (asumsi 1.000 USD per calon B2B dan 3 USD per pengguna baru B2C).
- Infrastruktur dan perawatan model (asumsi 6.000 dan 10.000 USD per tahun).

## 6. Angka kunci dari notebook 03

Pelanggan dimodelkan sebagai rantai Markov dengan tiga status: Calon, Aktif, Berhenti.

- **Per pelanggan aktif per tahun:** perusahaan 6.580 USD, vendor 10.200 USD, B2C premium 120 USD. Satu placement bernilai 27.003 USD.
- **Hitungan statis:** revenue 118.900 USD di 2027 naik ke 353.367 USD di 2031. Biaya 227.000 USD per tahun. Balik modal di tahun ke-5, NPV 5 tahun 37.340 USD.
- **Simulasi acak (5.000 kali, uplift dari MCMC):** peluang NPV positif 60,3%. Di 28,3% simulasi, bisnis belum balik modal dalam 5 tahun.
- **Nilai per pelanggan:** LTV / CAC perusahaan 5,5, vendor 15,3, B2C 3,0.
- **Model pencarian:** uplift 1,40 (rentang 90%: 1,20 sampai 1,62). Rasio manfaat/biaya 1,66. Tanpa model NPV bisnisnya -1.071 USD.
- **Tiga skenario:** NPV pesimis -453.934 USD, dasar 37.340 USD, optimis 798.859 USD.

Penilaian kami: per pelanggan bisnis ini sehat, tapi secara keseluruhan masih tipis. Biaya tetapnya besar dibanding jumlah pelanggan di tahun-tahun awal. Hasilnya sangat bergantung pada konversi, retensi, dan peluang lowongan terisi.

Dari 22 asumsi di notebook 03, 19 masih tebakan kami dan belum divalidasi ke calon pelanggan.

## 7. Risiko dan etika

- **Data pribadi.** Layanan ini memprofilkan orang sungguhan. Perlu dasar pemrosesan yang sah sesuai UU PDP (dan GDPR untuk kandidat di Eropa), plus cara mudah bagi peneliti untuk mengoreksi atau menghapus profilnya.
- **Bias.** Skor condong ke venue besar dan ke bidang yang banyak publikasinya. Urutan penulis tidak selalu menunjukkan peran. Orang yang ahli tapi jarang publikasi tidak terlihat.
- **Lisensi.** DBLP berlisensi CC0. Lisensi data ranking venue perlu dicek sebelum dipakai komersial.
- **Pasar.** Lowongan teknologi naik turun tajam. Di simulasi ini sudah dimasukkan sebagai faktor acak.

## Sumber

- DBLP, lisensi CC0: https://dblp.org/faq/1474677.html
- Indeed Hiring Lab, job postings tracker: https://github.com/hiring-lab/job_postings_tracker
- Indeed Hiring Lab, AI tracker: https://github.com/hiring-lab/ai-tracker
- JOLTS sektor Information, lowongan dan hires rate (BLS lewat FRED): https://fred.stlouisfed.org/series/JTU5100JOL dan https://fred.stlouisfed.org/series/JTU5100HIR
- BLS Occupational Employment and Wage Statistics, Mei 2025 (lewat API publik BLS): https://www.bls.gov/oes/
- Kisaran fee agensi rekrutmen: https://www.topechelon.com/blog/owner-issues/recruitment-agency-fee-structures/ dan https://recruiterflow.com/glossary/placement-fee/
- Harga LinkedIn Recruiter Lite: https://www.pin.com/blog/linkedin-recruiter-pricing-2026/
- Benchmark response rate InMail: https://www.zeliq.com/blog/linkedin-inmail
- Osterwalder & Pigneur (2010), *Business Model Generation*. Osterwalder dkk. (2014), *Value Proposition Design*.
- Provost & Fawcett (2013), *Data Science for Business* (kerangka expected value untuk cost-benefit).

Sumber fee, harga, dan response rate sebagian besar blog vendor. Angkanya kami pakai sebagai rentang, bukan angka pasti.
