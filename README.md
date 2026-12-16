# Clawd — Masaüstü Maskot ve Claude Code Durum Sistemi

Claude Code oturumlarını masaüstünde canlı maskotlarla takip eden, uyarı ve gün sonu reels özetlerini Telegram'a gönderen sistem.

## Klasör ve Bağlantı Düzeni

- **Gerçek Klasör:** `C:\isler\clawd`
- **NTFS Junction:** `%USERPROFILE%\Desktop\claudelocal\clawd` → `C:\isler\clawd`
- **Masaüstü Başlatıcı:** `launcher\Clawd.exe` (veya masaüstündeki kopyası `Desktop\Clawd.exe`)

## İlişkili Private Repolar

- **Telegram Teslim & Geri Yükleme:** `https://github.com/conquERROR76/telegram-bildirim`
- **Fiziksel Ekran (ESP32 CYD):** `https://github.com/conquERROR76/clawd-ekran` (`clawd_ekran/` içine klonlanır)

## Format Sonrası Geri Yükleme

En kolay yol `telegram-bildirim` reposundaki `kur.ps1` scriptini `-ClawdCek` parametresiyle çalıştırmaktır:

```powershell
cd "$env:USERPROFILE\Desktop\claudelocal\telegram_bildirim"
.\kur.ps1 -ClawdCek
```

Alternatif olarak manuel klonlama:

```powershell
git clone https://github.com/conquERROR76/clawd.git C:\isler\clawd
git clone https://github.com/conquERROR76/clawd-ekran.git C:\isler\clawd\clawd_ekran
cmd /c mklink /J "%USERPROFILE%\Desktop\claudelocal\clawd" "C:\isler\clawd"
```

> **Güvenlik:** `telegram.json`, `gizli.json` ve çalışma zamanı durum/log dosyaları `.gitignore` ile repo dışında tutulur.
