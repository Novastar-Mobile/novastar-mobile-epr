# NOVASTAR MOBILE ERP v5.3

Mobile-shop ERP for the UAE: POS & UAE VAT invoices, IMEI/warranty, job orders with spare/outsource cost,
purchases, cheques, payroll, FTA VAT-201 summary, Zebra labels, Bluetooth printing (RawBT), WhatsApp.

## Run
- **Windows**: install `NovastarMobileERP_Setup_v5.3.exe` (built by GitHub Actions). Data: `D:\NovastarMobileERP\Data`, backups: `...\Backups`, logs: `...\Logs`.
- **Android**: install the APK from the Releases page.
- **Any browser / phone on same Wi-Fi**: open `http://<PC-IP>:8080` (shown in Admin → Sync).

## Sync
Offline-first. Data saves instantly on the device, then merges (by ID + timestamp) with the PC server (LAN) and/or Firebase (cloud).
If the cloud session expires (Firebase test-mode rules last 30 days) a banner offers **Continue Offline/LAN**, **Update Cloud Settings** or **Retry** — no data is lost.

## Server backups (PC)
Daily backup on first save of each day, 30-minute snapshots while active, SQLite integrity-checked, 30 daily / 48 snapshots retained.
Admin → *Server Backup Center*: Backup Now, Download, Restore (a safety copy is taken before every restore).
API: `GET /api/health`, `/api/backups`, `/api/backup/<file>`; `POST /api/backup`, `/api/restore`.

## Release
`git tag v5.3.0 && git push --tags` → GitHub Actions builds the EXE installer + APK and publishes the release.

## Security & team (v5.3)
- Login screen with per-user PINs (SHA-256 + salt, never stored in plain text). 5 wrong PINs → 30 s lock. Session 12 h.
- Roles: **Admin** (everything, team & settings) • **Manager** (all operations) • **Cashier** (sales, invoices, items) • **Technician** (job orders).
- First run creates `admin` / `cashier` with the old default PINs and forces a PIN change at first login.
- Admin → *Team Members & Access*: add, edit, reset PIN, disable. At least one active Admin is always kept.
- LAN server token: auto-generated in `Data\config.json`; the PC app itself needs none. Phones/other PCs enter it in Admin → Sync. Without it `/api/*` returns 401.
- Deletes (items, jobs, contacts, expenses) now sync correctly to all devices (tombstones).
- Role checks run in the app UI; the LAN token protects the server API.
