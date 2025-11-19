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

## ⚙️ Windows TCP/IP Optimizasyonu (İsteğe Bağlı)

Çok sayıda bağlantı açarken (10,000+ izleyici) Windows TCP/IP ayarlarını optimize etmeniz isteğe bağlıdır. Bu ayarlar, bağlantıların daha hızlı açılmasını ve port'ların daha çabuk serbest kalmasını sağlar.

### TcpTimedWaitDelay ve MaxUserPort Ayarları

**TcpTimedWaitDelay:** TCP bağlantılarının TIME_WAIT durumunda ne kadar süre kalacağını belirler. Varsayılan 240 saniye (4 dakika) çok uzun olabilir, bu da port'ların serbest kalmasını engeller.

**MaxUserPort:** Kullanıcı tarafından kullanılabilecek maksimum port sayısını belirler. Varsayılan 5000, bu da aynı anda çok fazla bağlantı açmayı engelleyebilir.

### ⚠️ Önemli: Bazı Windows Sürümlerinde netsh Komutu Çalışmayabilir

Eğer `netsh int ipv4 set global tcptimedwaitdelay=30` komutu çalışmıyorsa veya ayar görünmüyorsa, aşağıdaki Registry Editor yöntemini kullanın.

### Yöntem 1: Registry Editor ile (Önerilen)

1. **Yönetici olarak PowerShell veya CMD açın:**
   - `Win + X` → "Windows PowerShell (Yönetici)" veya "Terminal (Yönetici)"
   - Veya Windows tuşuna basın → "PowerShell" yazın → Sağ tıklayın → "Yönetici olarak çalıştır"

2. **Registry Editor'ı açın:**
   - `Win + R` → `regedit` yazın → Enter
   - Veya PowerShell'de: `regedit`

3. **Şu anahtara gidin:**
   ```
   HKEY_LOCAL_MACHINE\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters
   ```

   ⚠️ **NOT:** Bu değerler varsayılan olarak **YOKTUR** - bunları **yeni eklemeniz** gerekiyor!

4. **TcpTimedWaitDelay değerini YENİ OLUŞTURUN:**
   - Sağ tıklayın → "New" (Yeni) → "DWORD (32-bit) Value" seçin
   - İsim olarak: `TcpTimedWaitDelay` yazın (büyük/küçük harf önemli!)
   - Enter'a basın
   - Oluşturduğunuz `TcpTimedWaitDelay` değerine çift tıklayın
   - "Value data" alanına: `30` yazın
   - "Base" bölümünde **Decimal** seçili olduğundan emin olun
   - OK (Tamam) butonuna tıklayın

5. **MaxUserPort değerini YENİ OLUŞTURUN:**
   - Tekrar sağ tıklayın → "New" (Yeni) → "DWORD (32-bit) Value" seçin
   - İsim olarak: `MaxUserPort` yazın (büyük/küçük harf önemli!)
   - Enter'a basın
   - Oluşturduğunuz `MaxUserPort` değerine çift tıklayın
   - "Value data" alanına: `65534` yazın
   - "Base" bölümünde **Decimal** seçili olduğundan emin olun
   - OK (Tamam) butonuna tıklayın

   ✅ **Kontrol:** Şimdi Parameters anahtarında `TcpTimedWaitDelay` ve `MaxUserPort` değerlerini görmelisiniz!

6. **Bilgisayarı yeniden başlatın** (ayarların etkili olması için)

### Yöntem 2: PowerShell ile Registry (Alternatif)

Yönetici PowerShell'de şu komutları çalıştırın:

```powershell
# TcpTimedWaitDelay'i ekle/ayarla (30 saniye)
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" -Name "TcpTimedWaitDelay" -Value 30 -PropertyType DWord -Force

# MaxUserPort'u ekle/ayarla (65534)
New-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" -Name "MaxUserPort" -Value 65534 -PropertyType DWord -Force

# Ayarları kontrol et
Get-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" | Select-Object TcpTimedWaitDelay, MaxUserPort
```

### Yöntem 3: netsh Komutu (Bazı Windows Sürümlerinde Çalışmayabilir)

```powershell
# Yönetici PowerShell'de
netsh int ipv4 set global tcptimedwaitdelay=30
netsh int ipv4 set global maxuserport=65534
netsh int ipv4 show global
```

### Önemli Notlar

- ✅ Bu ayarlar **sistem genelinde** etkilidir
- ✅ Bilgisayarı **yeniden başlattıktan sonra** etkili olur
- ✅ Bu ayarları yapmadan da bot çalışır, ancak yüksek izleyici sayılarında (10,000+) performans artışı sağlar
- ⚠️ **Ayarları geri almak isterseniz:**

Registry Editor'dan değerleri silin veya PowerShell'de:

```powershell
Remove-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" -Name "TcpTimedWaitDelay" -ErrorAction SilentlyContinue
Remove-ItemProperty -Path "HKLM:\SYSTEM\CurrentControlSet\Services\Tcpip\Parameters" -Name "MaxUserPort" -ErrorAction SilentlyContinue
```

### Varsayılan Değerler

- `TcpTimedWaitDelay`: 240 (saniye)
- `MaxUserPort`: 5000

## ⚠️ Uyarı

Bu bot eğitim amaçlıdır. Kick.com'un kullanım şartlarına uygun kullanın.

## 📄 Lisans

Bu proje eğitim amaçlıdır.

