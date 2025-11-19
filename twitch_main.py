import asyncio
import random
import json
import traceback
import tls_client
from websockets import connect, exceptions
import aiohttp
import requests

# User-Agent üretimi
def generate_user_agent():
    browsers = ['Mozilla/5.0', 'Chrome', 'Firefox', 'Opera', 'Edge']
    platforms = ['Windows NT 10.0; Win64; x64', 'Macintosh; Intel Mac OS X 10_15_7', 'X11; Linux x86_64']
    browser = random.choice(browsers)
    platform = random.choice(platforms)
    version = f"{random.randint(70, 115)}.0.{random.randint(1000, 4999)}.{random.randint(0, 150)}"
    return f"{browser} ({platform}) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/{version} Safari/537.36"

headers_template = {
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
    'Connection': 'keep-alive',
    'Upgrade-Insecure-Requests': '1',
    'Client-ID': 'kimne78kx3ncx6brgo4mv6wki5h1ko',  # Twitch public client ID
}

async def get_channel_info(session, channel_name, status_callback=None, stop_event=None):
    """Twitch kanal bilgilerini al"""
    # stop_event kontrolü
    try:
        if stop_event:
            if hasattr(stop_event, 'is_set') and stop_event.is_set():
                return None, None
            elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                return None, None
    except:
        pass
    
    # Kanal adını küçük harfe çevir ve temizle
    channel_name = channel_name.strip().lower()
    
    url = f'https://api.twitch.tv/helix/users?login={channel_name}'
    max_retries = 3
    for attempt in range(max_retries):
        # Her denemede stop_event kontrolü
        try:
            if stop_event:
                if hasattr(stop_event, 'is_set') and stop_event.is_set():
                    return None, None
                elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                    return None, None
        except:
            pass
        
        try:
            headers = {
                'Client-ID': headers_template['Client-ID'],
                'User-Agent': generate_user_agent()
            }
            if requests:
                r = await asyncio.to_thread(requests.get, url, headers=headers, timeout=10)
                status_code = r.status_code
                try:
                    data = r.json()
                except:
                    data = {}
            else:
                # aiohttp kullan
                async with aiohttp.ClientSession() as http_session:
                    async with http_session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as response:
                        status_code = response.status
                        try:
                            data = await response.json()
                        except:
                            data = {}
            
            # stop_event kontrolü (API çağrısından sonra)
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set') and stop_event.is_set():
                        return None, None
                    elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                        return None, None
            except:
                pass
            
            if status_code == 200:
                if data.get('data') and len(data['data']) > 0:
                    return data['data'][0]['id'], data['data'][0]['login']
                else:
                    # Kanal bulunamadı - API yanıtını debug et
                    # Sadece ilk denemede ve ilk worker'da detaylı log göster
                    if status_callback and attempt == 0:
                        # stop_event kontrolü callback'ten önce
                        try:
                            if stop_event:
                                if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                    return None, None
                                elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                    return None, None
                        except:
                            pass
                        # Debug: API yanıtını göster
                        debug_info = f"API Yanıtı: {str(data)[:200]}"
                        status_callback(f"⚠️ Kanal '{channel_name}' bulunamadı. {debug_info}")
                    elif status_callback and attempt == max_retries - 1:
                        # stop_event kontrolü callback'ten önce
                        try:
                            if stop_event:
                                if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                    return None, None
                                elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                    return None, None
                        except:
                            pass
                        status_callback(f"⚠️ Kanal '{channel_name}' bulunamadı. Lütfen kanal adını kontrol edin.")
            elif status_code == 401:
                # Unauthorized - Client ID geçersiz olabilir
                if status_callback and attempt == max_retries - 1:
                    try:
                        if stop_event:
                            if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                return None, None
                            elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                return None, None
                    except:
                        pass
                    status_callback(f"⚠️ Twitch API yetkilendirme hatası (401). Client ID geçersiz olabilir.")
            elif status_code == 429:  # Rate limit
                wait_time = (attempt + 1) * 2
                if status_callback:
                    try:
                        if stop_event:
                            if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                return None, None
                            elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                return None, None
                    except:
                        pass
                    status_callback(f"⚠️ Rate limit, {wait_time} saniye bekleniyor...")
                await asyncio.sleep(wait_time)
                continue
            else:
                if status_callback and attempt == max_retries - 1:
                    try:
                        if stop_event:
                            if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                return None, None
                            elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                return None, None
                    except:
                        pass
                    status_callback(f"⚠️ Twitch API hatası: HTTP {status_code}")
            return None, None
        except Exception as e:
            # stop_event kontrolü
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set') and stop_event.is_set():
                        return None, None
                    elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                        return None, None
            except:
                pass
            
            if status_callback and attempt == max_retries - 1:
                status_callback(f"⚠️ Kanal bilgisi alınamadı: {str(e)[:80]}")
            if attempt < max_retries - 1:
                await asyncio.sleep(1)
                continue
            return None, None
    return None, None

async def send_view(channel_name, channel_id, i, status_callback=None, stop_event=None, ip_callback=None, proxy=None):
    """Twitch viewer bağlantısı - HTTP istekleriyle video stream'e bağlan"""
    user_agent = generate_user_agent()
    
    # Twitch'in HLS stream URL'sini al
    stream_url = f"https://www.twitch.tv/{channel_name}"
    
    max_retries = 5
    for attempt in range(max_retries):
        try:
            # stop_event kontrolü (asyncio.Event veya threading.Event olabilir)
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set'):
                        if stop_event.is_set():
                            return
                    elif hasattr(stop_event, 'isSet'):  # threading.Event için
                        if stop_event.isSet():
                            return
            except:
                pass
            
            # Proxy varsa aiohttp kullan, yoksa normal requests kullan
            if proxy:
                try:
                    # Proxy formatı: ip:port veya http://ip:port
                    if not proxy.startswith("http://") and not proxy.startswith("https://"):
                        proxy_url = f"http://{proxy}"
                    else:
                        proxy_url = proxy
                    
                    async with aiohttp.ClientSession() as session:
                        headers = {
                            'User-Agent': user_agent,
                            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                            'Accept-Language': 'en-US,en;q=0.9',
                            'Referer': 'https://www.twitch.tv/',
                            'Origin': 'https://www.twitch.tv'
                        }
                        
                        # Twitch sayfasına bağlan (viewer olarak)
                        try:
                            async with session.get(
                                stream_url,
                                headers=headers,
                                proxy=proxy_url,
                                timeout=aiohttp.ClientTimeout(total=30)
                            ) as response:
                                if response.status == 200:
                                    # IP adresini tespit et
                                    if ip_callback:
                                        try:
                                            ip_callback(proxy.split(":")[0])
                                        except:
                                            pass
                                    
                                    if status_callback:
                                        status_callback(f"✅ Worker [{i}] Twitch bağlantısı başarılı! (Proxy: {proxy})")
                                    
                                    # Bağlantıyı uzun süre açık tut
                                    connection_duration = random.randint(300, 600)  # 5-10 dakika
                                    start_time = asyncio.get_event_loop().time()
                                    
                                    # Periyodik olarak ping gönder (bağlantıyı canlı tut)
                                    while True:
                                        # stop_event kontrolü
                                        try:
                                            if stop_event:
                                                if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                                    break
                                                elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                                    break
                                        except:
                                            pass
                                        
                                        elapsed = asyncio.get_event_loop().time() - start_time
                                        if elapsed >= connection_duration:
                                            break
                                        
                                        # Her 30 saniyede bir yeni istek gönder (viewer sayısını korumak için)
                                        await asyncio.sleep(30)
                                        
                                        try:
                                            async with session.get(
                                                stream_url,
                                                headers=headers,
                                                proxy=proxy_url,
                                                timeout=aiohttp.ClientTimeout(total=10)
                                            ) as ping_response:
                                                # Bağlantı aktif
                                                pass
                                        except:
                                            # Bağlantı hatası, yeniden dene
                                            break
                                    
                                    return
                        except Exception as e:
                            if status_callback and attempt == 0:
                                status_callback(f"⚠️ Worker [{i}] Proxy bağlantısı başarısız, normal bağlantı deneniyor...")
                except Exception as e:
                    # Proxy bağlantısı başarısız, normal bağlantıyı dene
                    if status_callback and attempt == 0:
                        status_callback(f"⚠️ Worker [{i}] Proxy bağlantısı başarısız, normal bağlantı deneniyor...")
            
            # Normal HTTP bağlantısı (proxy yok)
            # Twitch'e HTTP isteği gönder (viewer olarak)
            headers = {
                'User-Agent': user_agent,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.9',
                'Referer': 'https://www.twitch.tv/',
                'Origin': 'https://www.twitch.tv'
            }
            
            async with aiohttp.ClientSession() as session:
                try:
                    async with session.get(
                        stream_url,
                        headers=headers,
                        timeout=aiohttp.ClientTimeout(total=30)
                    ) as response:
                        if response.status == 200:
                            # IP adresini tespit et
                            if ip_callback:
                                try:
                                    # Public IP'yi almak için bir API çağrısı yapabiliriz
                                    # Şimdilik local IP'yi kullanmıyoruz
                                    pass
                                except:
                                    pass
                            
                            if status_callback:
                                status_callback(f"✅ Worker [{i}] Twitch bağlantısı başarılı!")
                            
                            # Bağlantıyı uzun süre açık tut
                            connection_duration = random.randint(300, 600)  # 5-10 dakika
                            start_time = asyncio.get_event_loop().time()
                            
                            # Periyodik olarak ping gönder (bağlantıyı canlı tut)
                            while True:
                                # stop_event kontrolü
                                try:
                                    if stop_event:
                                        if hasattr(stop_event, 'is_set') and stop_event.is_set():
                                            break
                                        elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                                            break
                                except:
                                    pass
                                
                                elapsed = asyncio.get_event_loop().time() - start_time
                                if elapsed >= connection_duration:
                                    break
                                
                                # Her 30 saniyede bir yeni istek gönder (viewer sayısını korumak için)
                                await asyncio.sleep(30)
                                
                                try:
                                    async with session.get(
                                        stream_url,
                                        headers=headers,
                                        timeout=aiohttp.ClientTimeout(total=10)
                                    ) as ping_response:
                                        # Bağlantı aktif
                                        pass
                                except:
                                    # Bağlantı hatası, yeniden dene
                                    break
                            
                            return
                except Exception as e:
                    # Hata durumunda retry yap
                    error_msg = str(e).lower()
                    if attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 5
                        if status_callback and attempt == 0:
                            if "timeout" in error_msg or "connection" in error_msg or "refused" in error_msg:
                                status_callback(f"⚠️ Worker [{i}] Bağlantı hatası, tekrar deneniyor... ({str(e)[:50]})")
                        await asyncio.sleep(wait_time)
                        continue
                    else:
                        if status_callback:
                            if "timeout" in error_msg or "connection" in error_msg or "refused" in error_msg:
                                status_callback(f"❌ Worker [{i}] Bağlantı hatası: {str(e)[:80]}")
                            else:
                                status_callback(f"❌ Worker [{i}] Hata: {str(e)[:80]}")
                        return
                        
        except Exception as e:
            # Hata durumunda retry yap
            error_msg = str(e).lower()
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5
                if status_callback and attempt == 0:
                    status_callback(f"⚠️ Worker [{i}] Hata, tekrar deneniyor... ({str(e)[:50]})")
                await asyncio.sleep(wait_time)
                continue
            else:
                if status_callback:
                    status_callback(f"❌ Worker [{i}] Kritik hata: {str(e)[:80]}")
                return

async def worker(i, channel, sem, status_callback=None, stop_event=None, ip_callback=None, proxy=None):
    """Worker fonksiyonu - her izleyici için çalışır"""
    async with sem:
        try:
            # stop_event kontrolü (asyncio.Event veya threading.Event olabilir)
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set'):
                        if stop_event.is_set():
                            return
                    elif hasattr(stop_event, 'isSet'):  # threading.Event için
                        if stop_event.isSet():
                            return
            except:
                pass
            
            # Twitch kanal bilgilerini al
            if tls_client:
                session = tls_client.Session(
                    client_identifier="chrome_110",
                    random_tls_extension_order=True
                )
                session.headers.update(headers_template)
                session.headers['User-Agent'] = generate_user_agent()
            else:
                # tls_client yoksa None kullan (aiohttp kullanılacak)
                session = None
            
            channel_id, channel_login = await get_channel_info(session, channel, status_callback, stop_event)
            
            # stop_event kontrolü
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set') and stop_event.is_set():
                        return
                    elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                        return
            except:
                pass
            
            if not channel_id:
                # stop_event kontrolü callback'ten önce
                try:
                    if stop_event:
                        if hasattr(stop_event, 'is_set') and stop_event.is_set():
                            return
                        elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                            return
                except:
                    pass
                
                # Sadece ilk birkaç worker için log göster (spam'i önlemek için)
                if status_callback and i < 3:
                    status_callback(f"❌ Worker [{i}] Kanal bulunamadı: {channel}")
                return
            
            # stop_event kontrolü
            try:
                if stop_event:
                    if hasattr(stop_event, 'is_set') and stop_event.is_set():
                        return
                    elif hasattr(stop_event, 'isSet') and stop_event.isSet():
                        return
            except:
                pass
            
            if status_callback and i < 5:  # İlk 5 worker için log göster
                status_callback(f"✅ Worker [{i}] Kanal bulundu: {channel} (ID: {channel_id})")
            
            # Viewer bağlantısı gönder
            await send_view(channel, channel_id, i, status_callback, stop_event, ip_callback, proxy)
            
        except Exception as e:
            if status_callback:
                status_callback(f"❌ Worker [{i}] Hata: {str(e)[:80]}")
            import traceback
            traceback.print_exc()

async def run_bot(channel, total_views, threads, progress_callback=None, status_callback=None, stop_event=None, ip_callback=None, proxy_list=None):
    """Twitch bot'unu çalıştır"""
    if status_callback:
        status_callback(f"🚀 Twitch bot başlatıldı! {total_views} izleyici gönderilecek...")
        
        # Semaphore limitini optimize et
        if total_views > 10000:
            effective_threads = min(threads, 1000)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (uzun süreli bağlantılar için)")
        elif total_views > 5000:
            effective_threads = min(threads, 800)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (orta izleyici için optimize edildi)")
        else:
            effective_threads = min(threads, 500)
            if status_callback:
                status_callback(f"📊 Thread limiti: {threads} → Semaphore: {effective_threads} (eşzamanlı bağlantı)")
        status_callback("")
    else:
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
        # stop_event kontrolü
        try:
            if stop_event:
                is_set = False
                if hasattr(stop_event, 'is_set'):
                    is_set = stop_event.is_set()
                elif hasattr(stop_event, 'isSet'):
                    is_set = stop_event.isSet()
                if is_set:
                    if status_callback:
                        status_callback(f"⏹ Yeni worker'lar oluşturulmuyor (durduruldu)")
                    break
        except:
            pass
        
        # Proxy seçimi (varsa)
        selected_proxy = None
        if proxy_list and len(proxy_list) > 0:
            selected_proxy = random.choice(proxy_list)
        
        task = asyncio.create_task(worker(i, channel, sem, status_callback, stop_event, ip_callback, selected_proxy))
        tasks.append(task)
        if progress_callback:
            progress_callback(i + 1, total_views)
        
        # Worker oluşturma hızı
        if total_views > 10000:
            sleep_time = random.uniform(0.1, 0.3)
        elif total_views > 5000:
            sleep_time = random.uniform(0.2, 0.4)
        elif threads > 500:
            sleep_time = random.uniform(0.3, 0.5)
        elif threads > 300:
            sleep_time = random.uniform(0.4, 0.6)
        elif threads > 100:
            sleep_time = random.uniform(0.5, 0.7)
        else:
            sleep_time = random.uniform(0.6, 0.8)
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
            # stop_event kontrolü
            try:
                if stop_event:
                    is_set = False
                    if hasattr(stop_event, 'is_set'):
                        is_set = stop_event.is_set()
                    elif hasattr(stop_event, 'isSet'):
                        is_set = stop_event.isSet()
                    if is_set:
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
            except:
                pass
            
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

