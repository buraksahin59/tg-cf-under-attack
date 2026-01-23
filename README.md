# Telegram Cloudflare Under Attack Mode Manager

Telegram bot ile Cloudflare alan adlarınızın Under Attack modunu yönetin.

## Özellikler

- 📋 Domain listesi üzerinden seçim yapma
- ✅ Under Attack Mode açma/kapama
- 🔍 Tüm domainlerin anlık durumunu kontrol etme
- 🔐 Her domain için ayrı Cloudflare API key desteği

## Kurulum

### 1. Gereksinimler

Python 3.8 veya üzeri gereklidir.

### 2. Paketleri Yükleme

```bash
pip install -r requirements.txt
```

### 3. Yapılandırma

#### 3.1. Telegram Bot Token

`.env` dosyası oluşturun:

```bash
cp .env.example .env
```

`.env` dosyasına Telegram bot token'ınızı ekleyin:

```
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
```

Telegram bot token almak için [@BotFather](https://t.me/BotFather) ile konuşun.

#### 3.2. Domain Yapılandırması

`config.json` dosyası oluşturun:

```bash
cp config.json.example config.json
```

`config.json` dosyasını düzenleyin ve domain bilgilerinizi ekleyin:

```json
{
  "domains": [
    {
      "name": "example.com",
      "zone_id": "YOUR_CLOUDFLARE_ZONE_ID",
      "global_api_key": "YOUR_CLOUDFLARE_GLOBAL_API_KEY",
      "email": "YOUR_CLOUDFLARE_EMAIL"
    },
    {
      "name": "another-domain.com",
      "zone_id": "ANOTHER_ZONE_ID",
      "global_api_key": "ANOTHER_GLOBAL_API_KEY",
      "email": "ANOTHER_EMAIL"
    }
  ]
}
```

**Not:** Eski yapılandırmalarla uyumluluk için `api_key` alanı da desteklenmektedir, ancak `global_api_key` kullanılması önerilir.

**Cloudflare Bilgilerini Bulma:**

- **Zone ID**: Cloudflare dashboard'da domain'inize gidin, sağ tarafta "Zone ID" görünecektir
- **Global API Key**: [Cloudflare Profile](https://dash.cloudflare.com/profile/api-tokens) sayfasına gidin, "API Keys" bölümünde "Global API Key" değerini kopyalayın
  - Global API Key tüm Cloudflare hesabınıza tam erişim sağlar, bu yüzden güvenli tutun
  - Alternatif olarak API Token kullanmak isterseniz, kodda değişiklik yapmanız gerekir
- **Email**: Cloudflare hesabınızın e-posta adresi

## Kullanım

### Botu Başlatma

```bash
python bot.py
```

### Telegram'da Kullanım

1. Botunuzu Telegram'da bulun ve `/start` komutunu gönderin
2. `/menu` komutu ile domain listesini görüntüleyin
3. Yönetmek istediğiniz domain'i seçin
4. "Under Attack Mode ON" veya "Under Attack Mode OFF" butonlarına tıklayın
5. `/status` komutu ile tüm domainlerin durumunu kontrol edin

### Komutlar

- `/start` - Botu başlat ve hoş geldin mesajını göster
- `/menu` - Domain listesini göster
- `/status` - Tüm domainlerin Under Attack durumunu kontrol et

## Proje Yapısı

```
tg-cf-under-attack/
├── bot.py                 # Ana Telegram bot dosyası
├── cloudflare_api.py      # Cloudflare API işlemleri
├── config.json            # Domain ve API key yapılandırması (oluşturulmalı)
├── config.json.example    # Yapılandırma örneği
├── requirements.txt       # Python bağımlılıkları
├── .env                   # Ortam değişkenleri (oluşturulmalı)
├── .env.example           # Ortam değişkenleri örneği
└── README.md             # Bu dosya
```

## Güvenlik Notları

- `config.json` ve `.env` dosyalarını asla Git'e commit etmeyin (`.gitignore` içinde)
- Global API Key'lerinizi güvenli tutun - bunlar tüm Cloudflare hesabınıza tam erişim sağlar
- Bot token'ınızı kimseyle paylaşmayın
- Bu bot Global API Key kullanır. Daha güvenli bir yaklaşım için API Token kullanımına geçiş yapılabilir (kod değişikliği gerekir)

## Sorun Giderme

### Bot çalışmıyor

- Telegram bot token'ının doğru olduğundan emin olun
- Bot'un Telegram'da aktif olduğundan emin olun

### Cloudflare API hatası

- Zone ID, API Key ve Email bilgilerinin doğru olduğundan emin olun
- API Key'in gerekli izinlere sahip olduğundan emin olun
- Cloudflare API'nin erişilebilir olduğundan emin olun

### Domain bulunamadı hatası

- `config.json` dosyasında domain adının doğru yazıldığından emin olun
- JSON formatının geçerli olduğundan emin olun

## Lisans

Bu proje özel kullanım içindir.
