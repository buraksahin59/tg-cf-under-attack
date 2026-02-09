# Telegram Cloudflare Under Attack Mode Manager

Telegram bot ile Cloudflare alan adlarınızın Under Attack modunu yönetin.

## Özellikler

- 📋 Domain listesi üzerinden seçim yapma
- ✅ Under Attack Mode açma/kapama
- 🔍 Tüm domainlerin anlık durumunu kontrol etme
- 🔐 Her domain için ayrı Cloudflare API key desteği
- ⏰ Under Attack modu açıldığında otomatik olarak 2 saat sonra kapatma
- 📱 Otomatik kapatma işlemi sonrası Telegram bildirimi
- 🛡️ Custom Rules (WAF) yönetimi
  - Her domain için Custom Rules listesini görüntüleme
  - Custom Rules'ları aktif/pasif etme
  - Her rule için son 24 saatteki event sayısını görüntüleme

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

`.env` dosyasına Telegram bot token'ınızı ve otomatik kapatma süresini ekleyin:

```
TELEGRAM_BOT_TOKEN=your_telegram_bot_token_here
AUTO_DISABLE_MINUTES=120
```

**Ortam Değişkenleri:**

- `TELEGRAM_BOT_TOKEN`: Telegram bot token'ınız (zorunlu)
  - Telegram bot token almak için [@BotFather](https://t.me/BotFather) ile konuşun
- `AUTO_DISABLE_MINUTES`: Under Attack modunun otomatik kapatılma süresi (dakika cinsinden, opsiyonel)
  - Varsayılan değer: `120` (2 saat)
  - Örnek: `60` (1 saat), `180` (3 saat), `30` (30 dakika)

#### 3.2. Domain Yapılandırması

`config.json` dosyası oluşturun:

```bash
cp config.json.example config.json
```

`config.json` dosyasını düzenleyin ve domain bilgilerinizi ekleyin:

```json
{
  "telegram_chat_id": "YOUR_TELEGRAM_CHAT_ID",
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

**Telegram Chat ID Nasıl Bulunur:**

Telegram chat ID'nizi bulmak için birkaç yöntem var:

1. **Bot ile Chat ID Öğrenme:**
   - Botunuzu Telegram'da bulun ve bir mesaj gönderin
   - Tarayıcınızda şu URL'yi açın: `https://api.telegram.org/bot<BOT_TOKEN>/getUpdates`
   - `<BOT_TOKEN>` yerine bot token'ınızı yazın
   - Gelen JSON yanıtında `"chat":{"id":...}` değerini bulun

2. **Grup Chat ID için:**
   - Botunuzu gruba ekleyin
   - Gruba bir mesaj gönderin
   - Yukarıdaki yöntemle chat ID'yi öğrenebilirsiniz
   - Grup chat ID'leri genellikle negatif sayılardır (örn: `-1001234567890`)

3. **Alternatif Yöntem:**
   - [@userinfobot](https://t.me/userinfobot) gibi botları kullanarak chat ID'nizi öğrenebilirsiniz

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
5. "Custom Rules" butonuna tıklayarak domain'e ait Custom Rules'ları görüntüleyin
   - Her rule için aktiflik durumu ve son 24 saatteki event sayısını görebilirsiniz
   - Aktif olan rule'ları pasif etmek veya pasif olanları aktif etmek için ilgili butona tıklayın
6. `/status` komutu ile tüm domainlerin durumunu kontrol edin

**Otomatik Kapatma Özelliği:**

Under Attack modu açıldığında, sistem otomatik olarak belirlenen süre sonunda (varsayılan: 2 saat / 120 dakika) modu kapatacak bir görev oluşturur. Bu görev tamamlandığında, yapılandırılmış Telegram chat ID'ye bir bildirim mesajı gönderilir. Under Attack modu manuel olarak kapatılırsa, otomatik kapatma görevi iptal edilir.

Otomatik kapatma süresini `.env` dosyasındaki `AUTO_DISABLE_MINUTES` değişkeni ile dakika cinsinden ayarlayabilirsiniz. Eğer bu değişken tanımlanmazsa, varsayılan olarak 120 dakika (2 saat) kullanılır.

### Komutlar

- `/start` - Botu başlat ve hoş geldin mesajını göster
- `/menu` - Domain listesini göster
- `/status` - Tüm domainlerin Under Attack durumunu kontrol et
- `/debug` - Rulesets bilgilerini göster (sorun giderme için)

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
