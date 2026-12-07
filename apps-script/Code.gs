/**
 * Rumah Visioner — pencatat formulir website ke Google Sheets.
 * Setiap pendaftaran Kakak Visioner dan pesan kontak tercatat sebagai satu baris.
 *
 * Cara pasang (sekali saja, ±5 menit):
 * 1. Buat Google Sheet baru, beri nama "Lead Website Rumah Visioner".
 * 2. Menu Ekstensi > Apps Script. Hapus isi editor, tempel seluruh kode ini, Simpan.
 * 3. Klik Terapkan (Deploy) > Deployment baru > pilih jenis "Aplikasi web".
 *    - Jalankan sebagai: Saya (akun Anda)
 *    - Yang memiliki akses: Siapa saja
 *    Klik Terapkan, izinkan akses, lalu salin "URL aplikasi web" (berakhiran /exec).
 * 4. Kirim URL itu ke tim website (atau tempel ke content/config.json pada "google_sheets_webapp_url").
 * Selesai. Tab "Kakak Visioner" dan "Kontak" akan terbentuk otomatis saat ada kiriman pertama.
 */
const SHEETS = { kakak: "Kakak Visioner", contact: "Kontak" };
const COLUMNS = {
  kakak: ["Waktu", "Nama", "WhatsApp", "Kota", "Minat", "Adik dipilih", "Rencana donasi/bulan", "Bahasa", "Halaman", "Status tindak lanjut"],
  contact: ["Waktu", "Nama/Lembaga", "Kontak", "Topik", "Pesan", "Bahasa", "Halaman", "Status tindak lanjut"]
};

function doPost(e) {
  const p = (e && e.parameter) || {};
  const form = SHEETS[p.form] ? p.form : "contact";
  const ss = SpreadsheetApp.getActiveSpreadsheet();
  let sh = ss.getSheetByName(SHEETS[form]);
  if (!sh) {
    sh = ss.insertSheet(SHEETS[form]);
    sh.appendRow(COLUMNS[form]);
    sh.getRange(1, 1, 1, COLUMNS[form].length).setFontWeight("bold");
    sh.setFrozenRows(1);
  }
  const clip = v => String(v || "").slice(0, 2000);
  const row = form === "kakak"
    ? [new Date(), clip(p.name), "'" + clip(p.phone), clip(p.city), clip(p.type), clip(p.child), clip(p.amount), clip(p.lang), clip(p.page), "Baru"]
    : [new Date(), clip(p.name), "'" + clip(p.phone), clip(p.topic), clip(p.message), clip(p.lang), clip(p.page), "Baru"];
  sh.appendRow(row);
  return ContentService.createTextOutput("ok");
}

function doGet() {
  return ContentService.createTextOutput("Rumah Visioner form logger is running.");
}
