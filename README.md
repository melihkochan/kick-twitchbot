# 🎮 Kick.com Bot - Modern UI

Kick.com platformu için modern bir arayüze sahip bot uygulaması.

## 📋 Özellikler

- ✨ Modern ve kullanıcı dostu arayüz (CustomTkinter)
- 🎯 Kolay kullanım
- 📊 Gerçek zamanlı ilerleme takibi
- 📝 Detaylı log sistemi
- ⚡ Yüksek performanslı asenkron işlemler

## 🚀 Kurulum

### 1. Python Kurulumu

Python 3.8 veya üzeri bir sürümün yüklü olduğundan emin olun:
```bash
python --version
```

### 2. Gerekli Paketleri Yükleme

Proje dizininde terminal açın ve şu komutu çalıştırın:

```bash
pip install -r requirements.txt
```

### 3. Uygulamayı Çalıştırma

```bash
python app.py
```

## 📖 Kullanım

1. **Kanal Adı**: İzleyici göndermek istediğiniz kanalın adını girin (örnek: `xqc`)
2. **İzleyici Sayısı**: Kaç izleyici göndermek istediğinizi girin
3. **Thread Sayısı**: Eşzamanlı çalışacak thread sayısını girin (önerilen: 50)
4. **Başlat** butonuna tıklayın

## ⚙️ Ayarlar

- **Thread Sayısı**: Çok yüksek değerler sunucu tarafından engellenebilir. Önerilen değer: 50
- **İzleyici Sayısı**: İstediğiniz kadar izleyici gönderebilirsiniz

## 📝 Notlar

- Bot çalışırken loglar gerçek zamanlı olarak görüntülenir
- İlerleme çubuğu ile kaç izleyicinin başlatıldığını takip edebilirsiniz
- Botu durdurmak için "Durdur" butonuna tıklayın

## 🛠️ Teknik Detaylar

- **Python 3.8+**
- **CustomTkinter**: Modern UI framework
- **tls-client**: TLS fingerprinting koruması
- **websockets**: WebSocket bağlantıları
- **asyncio**: Asenkron işlemler

## ⚙️ Windows TCP/IP Optimizasyonu (Önerilir)

Çok sayıda bağlantı açarken (10,000+ izleyici) Windows TCP/IP ayarlarını optimize etmeniz önerilir. Bu ayarlar, bağlantıların daha hızlı açılmasını ve port'ların daha çabuk serbest kalmasını sağlar.

### TcpTimedWaitDelay ve MaxUserPort Ayarları

**TcpTimedWaitDelay:** TCP bağlantılarının TIME_WAIT durumunda ne kadar süre kalacağını belirler. Varsayılan 240 saniye (4 dakika) çok uzun olabilir, bu da port'ların serbest kalmasını engeller.

**MaxUserPort:** Kullanıcı tarafından kullanılabilecek maksimum port sayısını belirler. Varsayılan 5000, bu da aynı anda çok fazla bağlantı açmayı engelleyebilir.

### Nasıl Yapılır?

1. **Yönetici olarak PowerShell veya CMD açın:**
   - Windows tuşuna basın
   - "PowerShell" yazın
   - Sağ tıklayın → "Yönetici olarak çalıştır"

2. **Aşağıdaki komutları sırayla çalıştırın:**

```powershell
# TcpTimedWaitDelay'i 30 saniyeye düşür (varsayılan: 240 saniye)
netsh int ipv4 set global tcptimedwaitdelay=30

# MaxUserPort'u 65534'e çıkar (varsayılan: 5000)
netsh int ipv4 set global maxuserport=65534

# Ayarları kontrol et
netsh int ipv4 show global
```

3. **Bilgisayarı yeniden başlatın** (ayarların etkili olması için)

### Önemli Notlar

- ✅ Bu ayarlar sistem genelinde etkilidir
- ✅ Bilgisayarı yeniden başlattıktan sonra etkili olur
- ✅ Bu ayarları yapmadan da bot çalışır, ancak yüksek izleyici sayılarında (10,000+) performans artışı sağlar
- ⚠️ Ayarları geri almak isterseniz:

```powershell
# Varsayılan değerlere dön
netsh int ipv4 set global tcptimedwaitdelay=240
netsh int ipv4 set global maxuserport=5000
```

### Alternatif: Registry Editor ile

1. `Win + R` → `regedit` yazın
2. Şu anahtarlara gidin:
   - `HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters`
3. Yeni DWORD değerleri oluşturun:
   - `TcpTimedWaitDelay` = `30` (decimal)
   - `MaxUserPort` = `65534` (decimal)
4. Bilgisayarı yeniden başlatın

## ⚠️ Uyarı

Bu bot eğitim amaçlıdır. Kick.com'un kullanım şartlarına uygun kullanın.

## 📄 Lisans

Bu proje eğitim amaçlıdır.

