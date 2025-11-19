import threading
import random
import time
import webbrowser
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.options import Options

class TwitchBot:
    def __init__(self, status_callback=None, stop_event=None, progress_callback=None, completion_callback=None):
        self.status_callback = status_callback
        self.stop_event = stop_event
        self.progress_callback = progress_callback
        self.completion_callback = completion_callback  # Bot tamamlandığında çağrılacak
        self.driver = None
        self.is_running = False
        
        self.proxy_list = [
            "https://www.blockaway.net",
            "https://www.croxyproxy.com",
            "https://www.croxyproxy.rocks",
            "https://www.croxyproxy.network",
            "https://www.croxyproxy.org",
            "https://www.youtubeunblocked.live"
        ]
        
        self.refresh_seconds = 180  # 3 dakika
    
    def start(self, channel, count, show_tabs=False, refresh_enabled=True, use_random_proxy=True, base_proxy=None):
        """Twitch botunu başlat"""
        if self.is_running:
            if self.status_callback:
                self.status_callback("⚠️ Bot zaten çalışıyor!")
            return
        
        self.is_running = True
        
        def run_in_thread():
            try:
                if self.status_callback:
                    self.status_callback("🚀 Twitch botu başlatılıyor...")
                
                options = Options()
                if not show_tabs:
                    options.add_argument('--headless')
                options.add_argument('--disable-dev-shm-usage')
                options.add_argument('--mute-audio')
                options.add_argument('--no-sandbox')
                options.add_argument('--disable-gpu')
                options.add_experimental_option('excludeSwitches', ['enable-logging'])
                
                if self.status_callback:
                    self.status_callback("🌐 Chrome başlatılıyor...")
                
                try:
                    self.driver = webdriver.Chrome(options=options)
                except Exception as e:
                    if self.status_callback:
                        self.status_callback(f"❌ Chrome driver hatası: {str(e)}")
                        self.status_callback("💡 Chrome driver yüklü değil. Lütfen Chrome ve ChromeDriver yükleyin!")
                    raise
                
                # İlk proxy'yi aç
                initial_proxy = base_proxy if base_proxy else random.choice(self.proxy_list)
                
                if self.status_callback:
                    self.status_callback(f"🌐 Proxy açılıyor: {initial_proxy}")
                
                try:
                    self.driver.get(initial_proxy)
                    time.sleep(2)  # Proxy yüklenmesi için bekle
                except Exception as e:
                    if self.status_callback:
                        self.status_callback(f"⚠️ Proxy açma hatası: {str(e)[:50]}")
                
                if self.status_callback:
                    self.status_callback(f"✅ {count} izleyici gönderiliyor...")
                
                # İzleyicileri gönder
                success_count = 0
                for i in range(count):
                    if self.stop_event and self.stop_event.is_set():
                        break
                    
                    if not self.is_running:
                        break
                    
                    try:
                        proxy = random.choice(self.proxy_list) if use_random_proxy else base_proxy
                        self.driver.execute_script(f"window.open('{proxy}')")
                        self.driver.switch_to.window(self.driver.window_handles[-1])
                        time.sleep(0.5)
                        
                        try:
                            # URL kutusunu bul (farklı selector'lar dene)
                            box = None
                            try:
                                box = self.driver.find_element(By.ID, 'url')
                            except:
                                try:
                                    box = self.driver.find_element(By.NAME, 'url')
                                except:
                                    try:
                                        box = self.driver.find_element(By.CSS_SELECTOR, 'input[type="text"]')
                                    except:
                                        try:
                                            box = self.driver.find_element(By.CSS_SELECTOR, 'input[placeholder*="url" i]')
                                        except:
                                            pass
                            
                            if box:
                                box.clear()
                                box.send_keys(f"https://www.twitch.tv/{channel}")
                                box.send_keys(Keys.RETURN)
                                success_count += 1
                                
                                # İlerleme güncelle
                                if self.progress_callback:
                                    self.progress_callback(success_count, count)
                                
                                # Her başarılı izleyici için callback
                                if self.status_callback:
                                    self.status_callback(f"✅ İzleyici {i + 1}/{count} gönderildi")
                                    
                                    # Her 5 izleyicide bir özet
                                    if (i + 1) % 5 == 0:
                                        self.status_callback(f"📊 İlerleme: {success_count}/{count} başarılı")
                            else:
                                if self.status_callback:
                                    self.status_callback(f"⚠️ URL kutusu bulunamadı (izleyici {i + 1})")
                        except Exception as e:
                            if self.status_callback:
                                self.status_callback(f"⚠️ İzleyici {i + 1} gönderilemedi: {str(e)[:50]}")
                    except Exception as e:
                        if self.status_callback:
                            self.status_callback(f"❌ Hata (izleyici {i + 1}): {str(e)[:50]}")
                    
                    # Kısa bekleme
                    time.sleep(0.3)
                
                if self.status_callback:
                    self.status_callback(f"✅ {success_count}/{count} izleyici gönderildi!")
                
                # Yenileme döngüsü
                if refresh_enabled and not (self.stop_event and self.stop_event.is_set()):
                    threading.Thread(target=self.refresh_loop, daemon=True).start()
                else:
                    # Refresh loop başlatılmadıysa bot tamamlandı
                    self.is_running = False
                    if self.completion_callback:
                        self.completion_callback()
                
                # Bot başarıyla tamamlandı, ama hala çalışıyor (refresh loop aktif)
                # is_running True kalacak, refresh loop çalışırken
                
            except Exception as e:
                if self.status_callback:
                    self.status_callback(f"❌ Hata: {str(e)}")
                self.is_running = False
                # Hata durumunda completion callback çağır
                if self.completion_callback:
                    self.completion_callback()
            # finally bloğunu kaldırdık çünkü refresh loop çalışırken is_running True olmalı
        
        threading.Thread(target=run_in_thread, daemon=True).start()
    
    def refresh_loop(self):
        """Sekmeleri periyodik olarak yenile"""
        while self.driver and self.is_running:
            if self.stop_event and self.stop_event.is_set():
                break
            
            for i in range(self.refresh_seconds, 0, -1):
                if not self.driver or not self.is_running:
                    return
                if self.stop_event and self.stop_event.is_set():
                    return
                time.sleep(1)
            
            try:
                for handle in self.driver.window_handles:
                    if self.stop_event and self.stop_event.is_set():
                        break
                    self.driver.switch_to.window(handle)
                    self.driver.refresh()
                if self.status_callback:
                    self.status_callback("🔄 Sekmeler yenilendi")
            except Exception as e:
                if self.status_callback:
                    self.status_callback(f"⚠️ Yenileme hatası: {str(e)[:50]}")
    
    def stop(self):
        """Botu durdur"""
        self.is_running = False
        if self.driver:
            try:
                self.driver.quit()
            except:
                pass
            self.driver = None
        if self.status_callback:
            self.status_callback("⏹ Twitch botu durduruldu")

