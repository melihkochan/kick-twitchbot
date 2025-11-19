import asyncio
import random
import json
import traceback
import tls_client
from websockets import connect, exceptions
import aiohttp

# User-Agent üretimi
def generate_user_agent():
    browsers = ['Mozilla/5.0', 'Chrome', 'Firefox', 'Opera', 'Edge']
    platforms = ['Windows NT 10.0; Win64; x64', 'Macintosh; Intel Mac OS X 10_15_7', 'X11; Linux x86_64']
    browser = random.choice(browsers)
    platform = random.choice(platforms)
    version = f"{random.randint(70, 115)}.0.{random.randint(1000, 4999)}.{random.randint(0, 150)}"
    return f"{browser} ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{version} Safari/537.36"

client_token = "e1393935a959b4020a4491574f6490129f678acdaa92760471263db43487f823"

headers_template = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
}

async def get_channel_id(session, channel_name):
    url = f'https://kick.com/api/v2/channels/{channel_name}'
    max_retries = 3
    for attempt in range(max_retries):
        try:
            r = await asyncio.to_thread(session.get, url)
            if r.status_code == 200:
                return r.json()["id"]
            elif r.status_code == 429:  # Rate limit
                wait_time = (attempt + 1) * 2
                await asyncio.sleep(wait_time)
                continue
            return None
        except Exception:
            if attempt < max_retries - 1:
                await asyncio.sleep(1)
                continue
            return None
    return None

async def get_token(session):
    max_retries = 3
    for attempt in range(max_retries):
        try:
            await asyncio.to_thread(session.get, "https://kick.com")
            session.headers["X-CLIENT-TOKEN"] = client_token
            r = await asyncio.to_thread(session.get, 'https://websockets.kick.com/viewer/v1/token')
            if r.status_code == 200:
                return r.json()["data"]["token"]
            elif r.status_code == 429:  # Rate limit
                wait_time = (attempt + 1) * 2
                await asyncio.sleep(wait_time)
                continue
            return None
        except Exception as e:
            if attempt < max_retries - 1:
                await asyncio.sleep(1)
                continue
            return None
    return None

async def send_view(token, channel_id, i, status_callback=None, stop_event=None, ip_callback=None, proxy=None):
    user_agent = generate_user_agent()
    url = f"wss://websockets.kick.com/viewer/v1/connect?token={token}"
    
    # WebSocket bağlantısı için retry mekanizması (daha fazla deneme)
    max_retries = 5  # 3'ten 5'e çıkar
    for attempt in range(max_retries):
        try:
            if stop_event and stop_event.is_set():
                return
            
            # WebSocket headers
            additional_headers = [
                ("User-Agent", user_agent),
                ("Origin", "https://kick.com"),
                ("Cookie", f"client_token={client_token}")
            ]
            
            # Proxy varsa aiohttp kullan, yoksa normal websockets kullan
            if proxy:
                # Proxy ile WebSocket bağlantısı (aiohttp kullan)
                try:
                    # Proxy formatı: ip:port veya http://ip:port
                    if not proxy.startswith("http://") and not proxy.startswith("https://"):
                        proxy_url = f"http://{proxy}"
                    else:
                        proxy_url = proxy
                    
                    async with aiohttp.ClientSession() as session:
                        async with session.ws_connect(
                            url,
                            headers={
                                "User-Agent": user_agent,
                                "Origin": "https://kick.com",
                                "Cookie": f"client_token={client_token}"
                            },
                            proxy=proxy_url,
                            timeout=aiohttp.ClientTimeout(total=60)
                        ) as ws:
                            # IP adresini tespit et (proxy IP'si)
                            if ip_callback:
                                try:
                                    # Proxy IP'sini almak için bir API çağrısı yapabiliriz
                                    # Ama şimdilik proxy'yi direkt kullan
                                    ip_callback(proxy.split(":")[0])
                                except:
                                    pass
                            
                            if status_callback:
                                status_callback(f"✅ Worker [{i}] WebSocket bağlantısı başarılı! (Proxy: {proxy})")
                            
                            # Handshake gönder
                            try:
                                await ws.send_json({
                                    "type": "channel_handshake",
                                    "data": {"message": {"channelId": channel_id}}
                                })
                                if status_callback:
                                    status_callback(f"✅ Worker [{i}] Kanal handshake gönderildi (Channel ID: {channel_id})")
                            except:
                                pass
                            
                            # Bağlantıyı uzun süre açık tut (izleyici sayısını korumak için)
                            connection_duration = random.randint(300, 600)  # 5-10 dakika (30-60 saniyeden artırıldı)
                            start_time = asyncio.get_event_loop().time()
                            
                            count = 0
                            while True:
                                if stop_event and stop_event.is_set():
                                    try:
                                        await ws.close()
                                    except:
                                        pass
                                    break
                                
                                elapsed = asyncio.get_event_loop().time() - start_time
                                if elapsed >= connection_duration:
                                    try:
                                        await ws.close()
                                    except:
                                        pass
                                    break
                                
                                count += 1
                                try:
                                    await ws.send_json({"type": "ping"})
                                except Exception as e:
                                    break
                                
                                if stop_event and stop_event.is_set():
                                    break
                                
                                await asyncio.sleep(10 + random.randint(1, 3))
                            
                            return
                except Exception as e:
                    # Proxy bağlantısı başarısız, normal bağlantıyı dene
                    if status_callback and attempt == 0:
                        status_callback(f"⚠️ Worker [{i}] Proxy bağlantısı başarısız, normal bağlantı deneniyor...")
                    # Normal bağlantıya geç (aşağıdaki kod devam edecek)
            
            # Normal WebSocket bağlantısı (proxy yok)
            # Timeout'ları çok artır (60 saniye connection timeout - daha uzun bekle)
            async with connect(
                url, 
                additional_headers=additional_headers, 
                ping_interval=None, 
                ping_timeout=None, 
                close_timeout=20,
                open_timeout=60  # Connection timeout'u çok artır (60 saniye)
            ) as ws:
                # IP adresini tespit et
                if ip_callback:
                    try:
                        if hasattr(ws, 'local_address') and ws.local_address:
                            local_ip = ws.local_address[0] if isinstance(ws.local_address, tuple) else str(ws.local_address)
                            ip_callback(local_ip)
                    except:
                        pass
                
                if status_callback:
                    status_callback(f"✅ Worker [{i}] WebSocket bağlantısı başarılı!")
                
                # Handshake gönder
                try:
                    await ws.send(json.dumps({
                        "type": "channel_handshake",
                        "data": {"message": {"channelId": channel_id}}
                    }))
                    if status_callback:
                        status_callback(f"✅ Worker [{i}] Kanal handshake gönderildi (Channel ID: {channel_id})")
                except:
                    pass
                
                # Bağlantıyı uzun süre açık tut (izleyici sayısını korumak için)
                # Bağlantılar kapanınca izleyici sayısı düşüyor, bu yüzden uzun süre açık tutmalıyız
                connection_duration = random.randint(300, 600)  # 5-10 dakika açık tut (30-60 saniyeden artırıldı)
                start_time = asyncio.get_event_loop().time()
                
                count = 0
                while True:
                    if stop_event and stop_event.is_set():
                        try:
                            await ws.close()
                        except:
                            pass
                        break
                    
                    # Süre doldu mu kontrol et
                    elapsed = asyncio.get_event_loop().time() - start_time
                    if elapsed >= connection_duration:
                        # Süre doldu, bağlantıyı kapat ve worker'ı bitir (Semaphore serbest kalır)
                        try:
                            await ws.close()
                        except:
                            pass
                        break
                    
                    count += 1
                    try:
                        await ws.send(json.dumps({"type": "ping"}))
                    except Exception as e:
                        # Bağlantı hatası, worker'ı bitir
                        break
                    
                    if stop_event and stop_event.is_set():
                        break
                    
                    # Ping gönder (bağlantıyı canlı tut)
                    await asyncio.sleep(10 + random.randint(1, 3))
            
            # Bağlantı başarılı, retry döngüsünden çık
            return
            
        except Exception as e:
            # Hata durumunda retry yap
            error_msg = str(e).lower()
            if attempt < max_retries - 1:
                # Retry yapılacak - daha uzun bekleme süreleri
                wait_time = (attempt + 1) * 5  # 5, 10, 15, 20 saniye bekle (daha uzun)
                if status_callback and attempt == 0:  # Sadece ilk hatada log göster
                    if "timeout" in error_msg or "connection" in error_msg or "refused" in error_msg:
                        status_callback(f"⚠️ Worker [{i}] WebSocket bağlantı hatası, tekrar deneniyor... ({str(e)[:50]})")
                await asyncio.sleep(wait_time)
                continue
            else:
                # Tüm retry'lar tükendi, hata log'u göster
                if status_callback:
                    if "timeout" in error_msg or "connection" in error_msg or "refused" in error_msg:
                        status_callback(f"❌ Worker [{i}] WebSocket bağlantı hatası: {str(e)[:80]}")
                    else:
                        status_callback(f"❌ Worker [{i}] WebSocket hatası: {str(e)[:80]}")
                return

async def worker(i, channel, sem, status_callback=None, stop_event=None, ip_callback=None, proxy=None):
    async with sem:
        try:
            if stop_event and stop_event.is_set():
                return
            
            if status_callback:
                status_callback(f"🔄 Worker [{i}] Başlatılıyor...")
            
            if stop_event and stop_event.is_set():
                return
            
            session = tls_client.Session(client_identifier="chrome_120", random_tls_extension_order=True)
            session.headers = headers_template.copy()
            session.headers["User-Agent"] = generate_user_agent()
            
            # Proxy desteği - HTTP istekleri için
            if proxy:
                try:
                    # Proxy formatı: ip:port veya http://ip:port
                    if not proxy.startswith("http://") and not proxy.startswith("https://"):
                        proxy_url = f"http://{proxy}"
                    else:
                        proxy_url = proxy
                    session.proxies = {
                        "http": proxy_url,
                        "https": proxy_url
                    }
                    if status_callback:
                        status_callback(f"🌐 Worker [{i}] Proxy kullanılıyor: {proxy}")
                except Exception as e:
                    if status_callback:
                        status_callback(f"⚠️ Worker [{i}] Proxy hatası: {str(e)[:50]}")
            
            if stop_event and stop_event.is_set():
                return
            
            # Token al (basit ve hızlı)
            token = await get_token(session)
            if not token:
                if status_callback:
                    status_callback(f"❌ Worker [{i}] Token alınamadı!")
                return
            
            if status_callback:
                status_callback(f"✅ Worker [{i}] Token başarıyla alındı")
            
            if stop_event and stop_event.is_set():
                return
            
            # Kanal ID al (basit ve hızlı)
            channel_id = await get_channel_id(session, channel)
            if not channel_id:
                if status_callback:
                    status_callback(f"❌ Worker [{i}] Kanal ID alınamadı! (Kanal: {channel})")
                return
            
            if status_callback:
                status_callback(f"✅ Worker [{i}] Kanal ID başarıyla alındı (ID: {channel_id})")
            
            if stop_event and stop_event.is_set():
                return
            
            # WebSocket bağlantısı
            await send_view(token, channel_id, i, status_callback, stop_event, ip_callback, proxy)
            
        except Exception as e:
            if status_callback:
                status_callback(f"❌ Worker [{i}] Beklenmeyen hata: {str(e)}")

async def run_bot(channel, total_views, threads, progress_callback=None, status_callback=None, stop_event=None, ip_callback=None, proxy_list=None):
    if status_callback:
        status_callback(f"🚀 Bot başlatıldı! {total_views} izleyici gönderilecek...")
        
        # Semaphore limitini optimize et
        # Bağlantılar 5-10 dakika açık kalacak, bu yüzden daha yüksek limit kullanabiliriz
        # Bağlantılar uzun süre açık kalacağı için Semaphore limitini artırmalıyız
        if total_views > 10000:
            # 10 bin+ için: Bağlantılar uzun süre açık kalacak, yüksek limit
            effective_threads = min(threads, 1000)  # Maksimum 1000 eşzamanlı (500'den artırıldı)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (uzun süreli bağlantılar için)")
        elif total_views > 5000:
            effective_threads = min(threads, 800)  # Maksimum 800 eşzamanlı (300'den artırıldı)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (orta izleyici için optimize edildi)")
        else:
            effective_threads = min(threads, 500)  # Maksimum 500 eşzamanlı (200'den artırıldı)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (eşzamanlı bağlantı)")
        status_callback("")
    else:
        # status_callback yoksa varsayılan değerleri kullan
        if total_views > 10000:
            effective_threads = min(threads, 1000)
        elif total_views > 5000:
            effective_threads = min(threads, 800)
        else:
            effective_threads = min(threads, 500)
    
    sem = asyncio.Semaphore(effective_threads)
    tasks = []
    
    if status_callback:
        status_callback(f"⏳ Worker'lar oluşturuluyor...")
    
    for i in range(total_views):
        if stop_event and stop_event.is_set():
            if status_callback:
                status_callback(f"⏹ Yeni worker'lar oluşturulmuyor (durduruldu)")
            break
        
        # Proxy seçimi (varsa)
        selected_proxy = None
        if proxy_list and len(proxy_list) > 0:
            selected_proxy = random.choice(proxy_list)
        
        task = asyncio.create_task(worker(i, channel, sem, status_callback, stop_event, ip_callback, selected_proxy))
        tasks.append(task)
        if progress_callback:
            progress_callback(i + 1, total_views)
        
        # Worker oluşturma hızı - rate limiting'i önlemek için çok yavaş
        if total_views > 10000:
            # 10 bin+ için: Rate limiting'i önlemek için çok yavaş
            sleep_time = random.uniform(0.1, 0.3)  # Çok yavaş ama stabil
        elif total_views > 5000:
            # 5 bin+ için: Yavaş
            sleep_time = random.uniform(0.2, 0.4)  # Yavaş
        elif threads > 500:
            sleep_time = random.uniform(0.3, 0.5)  # Daha yavaş
        elif threads > 300:
            sleep_time = random.uniform(0.4, 0.6)  # Çok yavaş
        elif threads > 100:
            sleep_time = random.uniform(0.5, 0.7)  # Çok çok yavaş
        else:
            sleep_time = random.uniform(0.6, 0.8)  # En yavaş
        await asyncio.sleep(sleep_time)
    
    if status_callback:
        status_callback(f"✅ Tüm worker'lar oluşturuldu! Toplam: {len(tasks)}")
        status_callback(f"⏳ Worker'lar çalışıyor, lütfen bekleyin...")
        status_callback("")
    
    # Task'ların başlaması için kısa bir süre bekle
    await asyncio.sleep(2)
    
    # Task'ları kontrol et ve durdur event'ini dinle
    try:
        while True:
            if stop_event and stop_event.is_set():
                if status_callback:
                    status_callback(f"⏹ Durdur sinyali alındı, tüm task'lar iptal ediliyor...")
                cancelled_count = 0
                for task in tasks:
                    if not task.done():
                        task.cancel()
                        cancelled_count += 1
                if status_callback and cancelled_count > 0:
                    status_callback(f"⏹ {cancelled_count} worker iptal edildi")
                if cancelled_count > 0:
                    await asyncio.sleep(0.5)
                break
            
            if all(task.done() for task in tasks):
                break
            
            await asyncio.sleep(0.1)
        
        # Task'ları topla
        try:
            results = await asyncio.gather(*tasks, return_exceptions=True)
            cancelled_count = sum(1 for r in results if isinstance(r, asyncio.CancelledError))
            if cancelled_count > 0 and status_callback:
                status_callback(f"⏹ Toplam {cancelled_count} worker iptal edildi ve bağlantılar kapatıldı")
        except Exception as e:
            if status_callback:
                status_callback(f"⚠️ Task toplama hatası: {str(e)}")
            
    except Exception as e:
        if status_callback:
            status_callback(f"❌ Kritik hata: {str(e)}")
    
    if status_callback:
        status_callback(f"✅ Bot işlemi tamamlandı!")
