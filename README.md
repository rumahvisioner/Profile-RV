# Website Rumah Visioner

Situs statis dua bahasa (Inggris di `/`, Indonesia di `/id/`). Setiap kali ada perubahan di GitHub, situs otomatis dibangun ulang dan terbit dalam 1–2 menit.

## Struktur

```
content/config.json        kontak, rekening & QRIS, URL Google Sheets, token analytics, angka dampak
content/posts/             artikel blog (Markdown): <slug>.en.md dan <slug>.id.md
assets/img/                foto
assets/css, assets/js      tampilan dan interaksi
build.py                   pembuat halaman (tidak perlu disentuh untuk update rutin)
apps-script/Code.gs        pencatat formulir ke Google Sheets
.github/workflows/         deploy otomatis ke GitHub Pages
```

## Update rutin, langsung dari browser (tanpa install apa pun)

**Menambah artikel**
1. Di GitHub, buka folder `content/posts` → **Add file → Create new file**.
2. Nama file: `judul-singkat.id.md` (versi Indonesia) dan, bila ada, `judul-singkat.en.md` (versi Inggris) dengan nama depan yang sama.
3. Isi dengan format ini, lalu **Commit changes**:

```
---
title: Judul artikel
date: 2026-12-15
category: story            (story = Cerita Anak, news = Kabar Kegiatan, insight = Wawasan)
image: nama-foto.jpg       (unggah dulu ke assets/img/)
focus: center 20%          (bagian foto yang dipertahankan saat dipotong; 20% = bagian atas/wajah)
author: Tim Rumah Visioner
excerpt: Ringkasan 1–2 kalimat untuk kartu blog.
---
Paragraf pertama.

## Subjudul

> Kutipan.

Paragraf berikutnya. **Teks tebal** dan [tautan](https://contoh.org) juga bisa.
```

Artikel hanya dalam satu bahasa tetap bisa terbit. Tombol bahasa di artikel itu akan mengarah ke halaman Blog bahasa lainnya.

**Privasi anak:** nama lengkap anak hanya boleh muncul di blog, dan hanya dengan izin anak dan wali. Di halaman lain gunakan inisial.

**Mengubah kontak, angka dampak, rekening, atau QRIS:** edit `content/config.json`.
- Rekening: isi `donation_bank`, `donation_account_number`, `donation_account_name` (harus atas nama yayasan).
- QRIS: unggah gambar ke `assets/img/` (mis. `qris.png`), lalu isi `donation_qris_image": "qris.png"`.
- Selama kosong, halaman Kakak Visioner menampilkan "rekening dikirim lewat WhatsApp".

## Pencatatan formulir ke Google Sheets
Ikuti petunjuk di bagian atas `apps-script/Code.gs`, lalu tempel URL `/exec` ke `google_sheets_webapp_url` di `config.json`. Setiap pendaftaran Kakak Visioner dan pesan kontak akan masuk ke tab terpisah, lengkap dengan kolom "Status tindak lanjut".

## Analytics (Cloudflare Web Analytics, gratis, tanpa banner cookie)
1. Daftar di dash.cloudflare.com → **Analytics & Logs → Web Analytics → Add a site** → isi `rumahvisioner.org`.
2. Pilih opsi JS snippet, salin nilai `token` dari kode yang diberikan.
3. Tempel ke `cloudflare_analytics_token` di `config.json`.
Jumlah pendaftar dari formulir bisa dilihat di Google Sheets di atas.

## Deploy pertama kali (sekali saja)
1. Buat repository baru di GitHub (Public), mis. `rumahvisioner-web`.
2. **Add file → Upload files** → seret seluruh isi folder ini (termasuk folder `.github`, `content`, `assets`, `apps-script`, dan `build.py`) → Commit.
   Jika folder `.github` tidak ikut terunggah (tersembunyi di beberapa komputer), buat manual: **Add file → Create new file**, nama `.github/workflows/deploy.yml`, tempel isinya.
3. **Settings → Pages → Build and deployment → Source: GitHub Actions**.
4. Buka tab **Actions** dan tunggu tanda centang hijau. Situs aktif di `https://<username>.github.io/rumahvisioner-web/`.
   Selama masih memakai alamat github.io, ubah `site_url` di `config.json` menjadi alamat itu agar sitemap dan tautan berbagi benar.
5. **Pindah ke rumahvisioner.org** (setelah disetujui tim, karena ini menggantikan WordPress): kembalikan `site_url` ke `https://rumahvisioner.org`, lalu di Settings → Pages isi Custom domain `rumahvisioner.org`. Di pengelola DNS domain, buat 4 record A ke `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` dan CNAME `www` → `<username>.github.io`. Centang **Enforce HTTPS**.
6. Daftarkan situs di **Google Search Console** (search.google.com/search-console) dan kirim `https://rumahvisioner.org/sitemap.xml`.

## Menjalankan di komputer sendiri (opsional)
```
python build.py
python -m http.server -d dist 8000      # buka http://localhost:8000
```
