# NOVASTAR MOBILE ERP v3.0 — Auto-Build Windows `.EXE` + Android `.APK` + Auto-Update

One GitHub repo builds BOTH:
- **`NovastarMobileERP.exe`** (Windows PC + LAN Server + SQLite daily backups)
- **`NOVASTAR-MOBILE.apk`** (Android Mobile App)

## 1) First Setup on GitHub
1. Extract this ZIP and push all files (including `.github/workflows/build-all.yml`) to your GitHub repo `main` branch.
2. Open the **Actions** tab → wait ~3 minutes for both **Build Windows EXE** and **Build Android APK** to turn green (`✓`).
3. Download **`NOVASTAR-WINDOWS-EXE`** and **`NOVASTAR-ANDROID-APK`** from Artifacts.

## 2) How to Publish an Auto-Update (Later)
Whenever you update `www/index.html` or `server.py`, push a version tag:
```bash
git add .
git commit -m "Update v3.1.0"
git tag v3.1.0
git push origin main --tags
```
GitHub Actions automatically builds both **`NovastarMobileERP.exe`** and **`NOVASTAR-MOBILE.apk`** and publishes a **GitHub Release**.

Inside the app (**Settings → GitHub Repo for Auto-Updates**), enter `your-username/novastar-mobile-erp`. Click **Check for Updates** — it immediately detects the latest release and shows direct download buttons for `.EXE` and `.APK` without losing your `erp_data.db` database!
