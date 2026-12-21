<div align="center">

<img src="docs/images/banner.png" alt="Clawd Desktop v1 Banner" width="100%" />

# Clawd Desktop

**Windows görev çubuğunun üstünde yürüyen, her Claude Code yazışmasını canlı piksel animasyonlarıyla canlandıran masaüstü maskot uygulaması**

[![Sürüm](https://img.shields.io/badge/Sürüm-v1%20Standalone-1DB954?style=for-the-badge&logo=github&logoColor=white)](https://github.com/conquERROR76/clawd-desktop/releases/tag/v1)
[![Buy Me a Coffee](https://img.shields.io/badge/Buy%20Me%20a%20Coffee-bykyo-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black)](https://buymeacoffee.com/bykyo)
[![Platform](https://img.shields.io/badge/Windows-10%20%2F%2011-0078D6?style=for-the-badge&logo=windows&logoColor=white)](#kurulum)
[![Python](https://img.shields.io/badge/Python-Stdlib%20Only-60A5FA?style=for-the-badge&logo=python&logoColor=white)](#kaynak-koddan-çalıştırma)
[![Lisans](https://img.shields.io/badge/Lisans-MIT-94A3B8?style=for-the-badge)](LICENSE)

[Özellikler](#özellikler) · [Animasyonlar](#animasyon-vitrini) · [Kurulum](#kurulum) · [Destek Ol](#destek-ol) · [ClawdPad (ESP32 Ekran)](https://github.com/conquERROR76/clawd-ekran)

</div>

---

> Harici donanım veya Python kurulumu gerektirmez. Tek dosya **`Clawd_Desktop_v1_Windows.exe`** indirip açtığında kurulum ekranı hem **masaüstü maskotlarını** (Claude Code hook'larıyla) hem de **Claude Code içi modu** (`CLAUDE_CODE_PLUGIN_DIRS` üzerinden mesaj kutusunun üstünde yaşayan piksel Clawd) otomatik kurar; eski `settings.json` dosyanı yedekler. Sistem tepsisinden dilediğin zaman **Mod olarak / Yalnızca masaüstü / İkisi birden** arasında anında geçiş yapabilirsin.

---

## Masaüstü Önizlemesi

<p align="center">
  <img src="docs/images/desktop_preview.png" alt="Clawd Desktop Gerçek Masaüstü Önizlemesi" width="95%" />
</p>

## Animasyon Vitrini

<p align="center">
  <img src="docs/images/animations_sheet.png" alt="Clawd Desktop Tüm Piksel Animasyonları" width="95%" />
</p>

---

## Özellikler

- **Claude Code içi mod (`mod/clawd` dahil!):** İstersen kurulumda tek tikle Claude Code mesaj kutusunun üstünde yaşayan piksel Clawd modunu da kurar (`/clawd durum | isim | renk | aksesuar | oyun | göz` komutları, fareyi takip eden gözler ve sistem tepsisinden **Mod / Masaüstü / İkisi birden** anında geçiş).
- **Her Claude Code yazışmasına bir maskot:** Yazışma kod yazıyorsa klavyeye basar, dosya okuyorsa kitap açar, arama yapıyorsa büyüteç tutar, onay bekliyorsa dikkat çeker, uzun bir iş bitince kutlama dansı yapar, uzun süre boşta kalırsa uyuyakalır.
- **Canlı sosyal davranışlar:** İki Clawd karşılaştığında kısa sohbet balonları çıkarır, arada bir gri kedi ziyarete gelir, sağ tıklayarak istediğin animasyonu (dans, müzik, kitap, resim, uyku, serbest mod) seçebilirsin.
- **Proje ve temaya göre aksesuarlar:** Yazışma başlığına veya proje klasörüne göre otomatik şapka, gözlük, 3D gözlük, kırmızı fular, kamera, taç veya papyon takar (`kurulum.py` üzerinden proje gruplarına kıyafet seçilebilir).
- **Tek tık kurulum & kaldırma:** İlk açılışta açılan kurulum penceresi `%LOCALAPPDATA%\Clawd` klasörüne kurulur, `~/.claude/settings.json` dosyasını yedekleyerek hook'ları ekler ve istersen tek tıkla her şeyi geri kaldırır.
- **İsteğe bağlı Telegram bildirimleri:** İstersen kurulumda kendi Telegram bot token + chat id bilgini girerek 10 dk onay bekleyen Clawd uyarısı, gün sonu karnesi veya gece özeti alabilirsin (kurmak zorunlu değil).
- **Sistem tepsisi kontrolü:** Sağ alttaki tepsi ikonundan görünüm modu, Kurulum / Ayarlar, `☕ Buy Me a Coffee` ve Çıkış tek tıkla erişilebilir.

---

## Kurulum

### Seçenek 1 — Tek Dosya Windows Uygulaması (Önerilen)
1. [Releases (v1)](https://github.com/conquERROR76/clawd-desktop/releases/tag/v1) sayfasından **`Clawd_Desktop_v1_Windows.exe`** dosyasını indirin.
2. Çift tıklayın; açılan **Clawd Desktop v1 — Kurulum** penceresinden tercihlerinizi seçip **Kur ve başlat** butonuna basın.
3. Claude Code'da yeni bir mesaj yazdığınızda görev çubuğunun üstünde Clawd belirecektir.

### Seçenek 2 — Kaynak Koddan Çalıştırma
Saf Python standart kütüphanesi (`tkinter` + `ctypes`) kullanır, harici paket gerekmez:

```powershell
git clone https://github.com/conquERROR76/clawd-desktop.git
cd clawd-desktop
pythonw clawd.py --ac
```

Tek dosya `.exe` paketlemek için:
```powershell
python -I launcher\paketle.py
```

---

## İlgili Proje

- **Fiziksel ESP32 CYD Ekran Deck'i:** Masaüstü ekran + 27 ekranlı dokunmatik kontrol merkezi için → [conquERROR76/clawd-ekran](https://github.com/conquERROR76/clawd-ekran)

---

## Destek Ol

Clawd Desktop tamamen ücretsiz ve açık kaynaklıdır. İşine yaradıysa bir kahve ısmarlayarak destek olabilirsin ☕

<p align="center">
  <a href="https://buymeacoffee.com/bykyo">
    <img src="https://img.shields.io/badge/Buy%20Me%20a%20Coffee-buymeacoffee.com%2Fbykyo-FFDD00?style=for-the-badge&logo=buy-me-a-coffee&logoColor=black" alt="Buy Me a Coffee" />
  </a>
</p>

## Lisans

- **MIT Lisansı** — [LICENSE](LICENSE)
