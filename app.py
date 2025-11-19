import customtkinter as ctk
import asyncio
import threading
import queue
import socket
import requests
import time
from main import run_bot
from datetime import datetime, timedelta
from PIL import Image
import os

# CustomTkinter tema ayarları
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class PlatformSelector(ctk.CTk):
    """Platform seçim ekranı (Kick/Twitch)"""
    def __init__(self):
        super().__init__()
        self.selected_platform = None
        
        self.title("🎮 Platform Seçimi")
        self.geometry("700x500")
        self.resizable(False, False)
        
        # Ana frame
        main_frame = ctk.CTkFrame(self)
        main_frame.pack(fill="both", expand=True, padx=40, pady=40)
        
        # Başlık
        title_label = ctk.CTkLabel(
            main_frame,
            text="Platform Seçin",
            font=ctk.CTkFont(size=32, weight="bold")
        )
        title_label.pack(pady=(20, 30))
        
        # Butonlar frame
        button_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
        button_frame.pack(pady=20)
        
        # Kick butonu (görsel ile)
        kick_frame = ctk.CTkFrame(button_frame, fg_color="transparent")
        kick_frame.pack(side="left", padx=20)
        
        # Kick görseli
        kick_img_path = "kick.png"
        if os.path.exists(kick_img_path):
            try:
                kick_img = Image.open(kick_img_path)
                kick_img = kick_img.resize((120, 120), Image.Resampling.LANCZOS)
                kick_photo = ctk.CTkImage(light_image=kick_img, dark_image=kick_img, size=(120, 120))
                kick_img_label = ctk.CTkLabel(kick_frame, image=kick_photo, text="")
                kick_img_label.pack(pady=(0, 10))
            except:
                pass
        
        kick_btn = ctk.CTkButton(
            kick_frame,
            text="🎮 Kick.com",
            command=lambda: self.select_platform("kick"),
            width=200,
            height=50,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#53FC18",
            hover_color="#45D014"
        )
        kick_btn.pack()
        
        # Twitch butonu (görsel ile)
        twitch_frame = ctk.CTkFrame(button_frame, fg_color="transparent")
        twitch_frame.pack(side="left", padx=20)
        
        # Twitch görseli
        twitch_img_path = "Twitch_mit_Glitch.png"
        if os.path.exists(twitch_img_path):
            try:
                twitch_img = Image.open(twitch_img_path)
                twitch_img = twitch_img.resize((120, 120), Image.Resampling.LANCZOS)
                twitch_photo = ctk.CTkImage(light_image=twitch_img, dark_image=twitch_img, size=(120, 120))
                twitch_img_label = ctk.CTkLabel(twitch_frame, image=twitch_photo, text="")
                twitch_img_label.pack(pady=(0, 10))
            except:
                pass
        
        twitch_btn = ctk.CTkButton(
            twitch_frame,
            text="📺 Twitch",
            command=lambda: self.select_platform("twitch"),
            width=200,
            height=50,
            font=ctk.CTkFont(size=18, weight="bold"),
            fg_color="#9146FF",
            hover_color="#7A3BD9"
        )
        twitch_btn.pack()
        
        # Bilgi
        info_label = ctk.CTkLabel(
            main_frame,
            text="İzleyici göndermek istediğiniz platformu seçin",
            font=ctk.CTkFont(size=14),
            text_color="gray"
        )
        info_label.pack(pady=(30, 0))
    
    def select_platform(self, platform):
        self.selected_platform = platform
        self.destroy()

class KickBotApp(ctk.CTk):
    def __init__(self, platform="kick"):
        super().__init__()
        self._is_destroyed = False  # Pencere destroy edildi mi kontrolü
        
        self.platform = platform  # "kick" veya "twitch"
        
        if platform == "kick":
            self.title("🎮 Kick.com Bot - Modern UI")
        else:
            self.title("📺 Twitch Bot - Modern UI")
        
        self.geometry("1400x900")
        self.resizable(True, True)
        
        # Bot durumu
        self.is_running = False
        self.bot_task = None
        self.start_time = None
        self.progress_start_time = None  # İlerleme başlangıç zamanı
        self.duration_minutes = 0
        self.stop_timer = None
        self.stop_event = None  # Durdur event'i
        self.bot_loop = None  # Asyncio loop referansı
        self.target_views = 0  # Hedef izleyici sayısı
        self.current_progress = 0  # Mevcut ilerleme
        self.total_views = 0  # Toplam izleyici
        self.success_history = []  # Başarılı bağlantı zaman geçmişi (tahmini bitiş için)
        self.workers_started = 0  # Başlatılan worker sayısı
        self.total_workers = 0  # Toplam worker sayısı
        
        # İstatistikler
        self.stats = {
            'total': 0,
            'started': 0,
            'success': 0,
            'failed': 0,
            'active': 0,
            'token_success': 0,
            'token_failed': 0,
            'channel_success': 0,
            'channel_failed': 0,
            'websocket_success': 0,
            'websocket_failed': 0,
            'ips': set()  # IP adresleri
        }
        
        # Thread-safe mesaj kuyruğu
        self.message_queue = queue.Queue()
        
        self.setup_ui()
        
        # Mesaj kuyruğunu kontrol et
        self.check_queue()
        
        # Zamanlayıcı güncellemesi
        self.update_timer()
    
    def fetch_proxies(self):
        """İnternetten otomatik proxy listesi çek"""
        import threading
        
        def fetch_in_thread():
            self.fetch_proxy_btn.configure(state="disabled", text="⏳ Çekiliyor...")
            self.log_direct("🌐 Proxy listesi çekiliyor...")
            
            try:
                proxies = []
                
                # Kaynak 1: ProxyScrape API
                try:
                    response = requests.get(
                        "https://api.proxyscrape.com/v2/?request=get&protocol=http&timeout=10000&country=all&ssl=all&anonymity=all",
                        timeout=10
                    )
                    if response.status_code == 200:
                        proxy_lines = response.text.strip().split("\n")
                        for line in proxy_lines:
                            line = line.strip()
                            if line and ":" in line:
                                proxies.append(line)
                        self.log_direct(f"✅ ProxyScrape: {len(proxy_lines)} proxy bulundu")
                except Exception as e:
                    self.log_direct(f"⚠️ ProxyScrape hatası: {str(e)[:50]}")
                
                # Kaynak 2: Geonode API
                try:
                    response = requests.get(
                        "https://proxylist.geonode.com/api/proxy-list?limit=500&page=1&sort_by=lastChecked&sort_type=desc&protocols=http%2Chttps",
                        timeout=10
                    )
                    if response.status_code == 200:
                        data = response.json()
                        if "data" in data:
                            for proxy in data["data"]:
                                if "ip" in proxy and "port" in proxy:
                                    proxies.append(f"{proxy['ip']}:{proxy['port']}")
                        self.log_direct(f"✅ Geonode: {len(data.get('data', []))} proxy bulundu")
                except Exception as e:
                    self.log_direct(f"⚠️ Geonode hatası: {str(e)[:50]}")
                
                # Kaynak 3: GitHub raw (backup)
                try:
                    response = requests.get(
                        "https://raw.githubusercontent.com/TheSpeedX/PROXY-List/master/http.txt",
                        timeout=10
                    )
                    if response.status_code == 200:
                        proxy_lines = response.text.strip().split("\n")
                        for line in proxy_lines:
                            line = line.strip()
                            if line and ":" in line:
                                proxies.append(line)
                        self.log_direct(f"✅ GitHub: {len(proxy_lines)} proxy bulundu")
                except Exception as e:
                    self.log_direct(f"⚠️ GitHub hatası: {str(e)[:50]}")
                
                # Tekrarları kaldır
                unique_proxies = list(set(proxies))
                
                if unique_proxies:
                    # Proxy alanına yaz
                    proxy_text_content = "\n".join(unique_proxies[:1000])  # Maksimum 1000 proxy
                    self.proxy_text.delete("1.0", "end")
                    self.proxy_text.insert("1.0", proxy_text_content)
                    self.log_direct(f"✅ Toplam {len(unique_proxies)} benzersiz proxy bulundu ve yüklendi!")
                    self.log_direct(f"ℹ️ İlk 1000 proxy gösteriliyor (toplam: {len(unique_proxies)})")
                else:
                    self.log_direct("❌ Hiç proxy bulunamadı. Lütfen manuel olarak ekleyin.")
                
            except Exception as e:
                self.log_direct(f"❌ Proxy çekme hatası: {str(e)}")
            finally:
                self.fetch_proxy_btn.configure(state="normal", text="🔄 Otomatik Çek")
        
        threading.Thread(target=fetch_in_thread, daemon=True).start()
    
    def get_public_ip(self):
        """Public IP adresini al"""
        try:
            response = requests.get('https://api.ipify.org', timeout=3)
            return response.text
        except:
            try:
                response = requests.get('https://ifconfig.me', timeout=3)
                return response.text
            except:
                return "Bilinmiyor"
    
    def setup_ui(self):
        # Ana container - 2 kolonlu layout
        main_container = ctk.CTkFrame(self)
        main_container.pack(fill="both", expand=True, padx=15, pady=15)
        
        # Sol kolon - Kontroller ve Loglar
        left_column = ctk.CTkFrame(main_container)
        left_column.pack(side="left", fill="both", expand=True, padx=(0, 10))
        
        # Sağ kolon - İstatistikler
        right_column = ctk.CTkFrame(main_container)
        right_column.pack(side="right", fill="y", padx=(10, 0))
        right_column.configure(width=400)
        
        # === SOL KOLON ===
        
        # Başlık frame (geri dön butonu ile)
        title_frame = ctk.CTkFrame(left_column, fg_color="transparent")
        title_frame.pack(fill="x", padx=15, pady=(15, 20))
        
        # Geri dön butonu
        back_btn = ctk.CTkButton(
            title_frame,
            text="← Geri Dön",
            command=self.go_back_to_selector,
            width=100,
            height=35,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#2b2b2b",
            hover_color="#3b3b3b"
        )
        back_btn.pack(side="left", padx=(0, 10))
        
        # Başlık
        if self.platform == "kick":
            title_text = "🎮 Kick.com Bot"
        else:
            title_text = "📺 Twitch Bot"
        
        title_label = ctk.CTkLabel(
            title_frame,
            text=title_text,
            font=ctk.CTkFont(size=28, weight="bold")
        )
        title_label.pack(side="left", fill="x", expand=True)
        
        # Kontrol paneli
        control_frame = ctk.CTkFrame(left_column)
        control_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        # Grid layout için
        grid_frame = ctk.CTkFrame(control_frame)
        grid_frame.pack(fill="x", padx=15, pady=15)
        
        # Satır 1: Kanal adı
        channel_label = ctk.CTkLabel(
            grid_frame,
            text="📺 Kanal Adı:",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        channel_label.grid(row=0, column=0, sticky="w", padx=(0, 10), pady=5)
        
        self.channel_entry = ctk.CTkEntry(
            grid_frame,
            placeholder_text="örnek: xqc",
            font=ctk.CTkFont(size=13),
            height=35
        )
        self.channel_entry.grid(row=0, column=1, sticky="ew", padx=(0, 10), pady=5)
        
        # Satır 2: İzleyici sayısı
        views_label = ctk.CTkLabel(
            grid_frame,
            text="👥 İzleyici Sayısı:",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        views_label.grid(row=1, column=0, sticky="w", padx=(0, 10), pady=5)
        
        views_info = ctk.CTkLabel(
            grid_frame,
            text="ℹ️ Hedef sayıya ulaşınca otomatik durur",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        views_info.grid(row=1, column=2, sticky="w", padx=(5, 0), pady=5)
        
        self.views_entry = ctk.CTkEntry(
            grid_frame,
            placeholder_text="örnek: 100",
            font=ctk.CTkFont(size=13),
            height=35
        )
        self.views_entry.grid(row=1, column=1, sticky="ew", padx=(0, 10), pady=5)
        
        # Satır 3: Thread sayısı
        threads_label = ctk.CTkLabel(
            grid_frame,
            text="⚙️ Eşzamanlı Thread:",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        threads_label.grid(row=2, column=0, sticky="w", padx=(0, 10), pady=5)
        
        threads_info = ctk.CTkLabel(
            grid_frame,
            text="ℹ️ Aynı anda çalışacak bağlantı sayısı (50-200 önerilir, 50k için: 100-150)",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        threads_info.grid(row=2, column=2, sticky="w", padx=(5, 0), pady=5)
        
        self.threads_entry = ctk.CTkEntry(
            grid_frame,
            placeholder_text="50",
            font=ctk.CTkFont(size=13),
            height=35
        )
        self.threads_entry.insert(0, "50")
        self.threads_entry.grid(row=2, column=1, sticky="ew", padx=(0, 10), pady=5)
        
        # Satır 4: Süre ayarı
        duration_label = ctk.CTkLabel(
            grid_frame,
            text="⏱️ Çalışma Süresi (dakika):",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        duration_label.grid(row=3, column=0, sticky="w", padx=(0, 10), pady=5)
        
        duration_info = ctk.CTkLabel(
            grid_frame,
            text="ℹ️ 0 = süresiz çalışır",
            font=ctk.CTkFont(size=10),
            text_color="gray"
        )
        duration_info.grid(row=3, column=2, sticky="w", padx=(5, 0), pady=5)
        
        self.duration_entry = ctk.CTkEntry(
            grid_frame,
            placeholder_text="0 (süresiz)",
            font=ctk.CTkFont(size=13),
            height=35
        )
        self.duration_entry.insert(0, "0")
        self.duration_entry.grid(row=3, column=1, sticky="ew", padx=(0, 10), pady=5)
        
        # Satır 5: Proxy listesi (opsiyonel)
        proxy_label = ctk.CTkLabel(
            grid_frame,
            text="🌐 Proxy (Opsiyonel):",
            font=ctk.CTkFont(size=13, weight="bold")
        )
        proxy_label.grid(row=4, column=0, sticky="nw", padx=(0, 10), pady=5)
        
        proxy_info = ctk.CTkLabel(
            grid_frame,
            text="ℹ️ Format: ip:port (her satıra bir proxy)\nBoş bırakırsanız kendi IP'niz kullanılır",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        )
        proxy_info.grid(row=4, column=2, sticky="w", padx=(5, 0), pady=5)
        
        # Proxy alanı ve otomatik çekme butonu için frame
        proxy_input_frame = ctk.CTkFrame(grid_frame)
        proxy_input_frame.grid(row=4, column=1, sticky="ew", padx=(0, 10), pady=5)
        proxy_input_frame.columnconfigure(0, weight=1)
        
        self.proxy_text = ctk.CTkTextbox(
            proxy_input_frame,
            font=ctk.CTkFont(size=11, family="Consolas"),
            height=60
        )
        self.proxy_text.grid(row=0, column=0, sticky="ew", padx=(0, 5))
        
        # Otomatik proxy çekme butonu
        self.fetch_proxy_btn = ctk.CTkButton(
            proxy_input_frame,
            text="🔄 Otomatik Çek",
            command=self.fetch_proxies,
            width=120,
            height=60,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color="#2b2b2b",
            hover_color="#3b3b3b"
        )
        self.fetch_proxy_btn.grid(row=0, column=1, sticky="ns")
        
        grid_frame.columnconfigure(1, weight=1)
        
        # Butonlar
        button_frame = ctk.CTkFrame(control_frame)
        button_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.start_button = ctk.CTkButton(
            button_frame,
            text="🚀 Başlat",
            command=self.start_bot,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            fg_color="#00C851",
            hover_color="#00A043"
        )
        self.start_button.pack(side="left", padx=5, pady=10, fill="x", expand=True)
        
        self.stop_button = ctk.CTkButton(
            button_frame,
            text="⏹ Durdur",
            command=self.stop_bot,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            fg_color="#FF4444",
            hover_color="#CC0000",
            state="disabled"
        )
        self.stop_button.pack(side="left", padx=5, pady=10, fill="x", expand=True)
        
        # Sıfırla butonu
        self.reset_button = ctk.CTkButton(
            button_frame,
            text="🔄 Sıfırla",
            command=self.reset_stats,
            font=ctk.CTkFont(size=16, weight="bold"),
            height=45,
            fg_color="#FF8800",
            hover_color="#CC6600"
        )
        self.reset_button.pack(side="left", padx=5, pady=10, fill="x", expand=True)
        
        # İlerleme çubuğu
        progress_frame = ctk.CTkFrame(left_column)
        progress_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        progress_title_frame = ctk.CTkFrame(progress_frame)
        progress_title_frame.pack(fill="x", padx=15, pady=(15, 5))
        
        progress_label = ctk.CTkLabel(
            progress_title_frame,
            text="📊 İlerleme",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        progress_label.pack(side="left")
        
        self.eta_progress_label = ctk.CTkLabel(
            progress_title_frame,
            text="⏰ Tahmini: -",
            font=ctk.CTkFont(size=11),
            text_color="#FFA500"
        )
        self.eta_progress_label.pack(side="right")
        
        self.progress_bar = ctk.CTkProgressBar(progress_frame)
        self.progress_bar.set(0)
        self.progress_bar.pack(fill="x", padx=15, pady=(0, 5))
        
        self.progress_label = ctk.CTkLabel(
            progress_frame,
            text="Başarılı: 0 / Hedef: 0",
            font=ctk.CTkFont(size=12)
        )
        self.progress_label.pack(anchor="w", padx=15, pady=(0, 15))
        
        # Log alanı
        log_frame = ctk.CTkFrame(left_column)
        log_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        log_title_frame = ctk.CTkFrame(log_frame)
        log_title_frame.pack(fill="x", padx=10, pady=(10, 5))
        
        log_title = ctk.CTkLabel(
            log_title_frame,
            text="📋 Detaylı Loglar",
            font=ctk.CTkFont(size=16, weight="bold")
        )
        log_title.pack(side="left", padx=10, pady=5)
        
        # Scrollable text area
        self.log_text = ctk.CTkTextbox(
            log_frame,
            font=ctk.CTkFont(size=11, family="Consolas"),
            wrap="word"
        )
        self.log_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # === SAĞ KOLON - İSTATİSTİKLER ===
        
        stats_title = ctk.CTkLabel(
            right_column,
            text="📊 Canlı İstatistikler",
            font=ctk.CTkFont(size=20, weight="bold")
        )
        stats_title.pack(pady=(20, 15))
        
        # Zamanlayıcı
        timer_frame = ctk.CTkFrame(right_column)
        timer_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        self.timer_label = ctk.CTkLabel(
            timer_frame,
            text="⏱️ Çalışma Süresi: 00:00:00",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color="#00C851"
        )
        self.timer_label.pack(pady=10)
        
        self.remaining_label = ctk.CTkLabel(
            timer_frame,
            text="⏳ Kalan Süre: -",
            font=ctk.CTkFont(size=12)
        )
        self.remaining_label.pack(pady=(0, 5))
        
        
        # Genel istatistikler
        general_frame = ctk.CTkFrame(right_column)
        general_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        general_title = ctk.CTkLabel(
            general_frame,
            text="📈 Genel Durum",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        general_title.pack(pady=(10, 10))
        
        self.stats_total_label = ctk.CTkLabel(
            general_frame,
            text="📦 Toplam: 0",
            font=ctk.CTkFont(size=13)
        )
        self.stats_total_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_started_label = ctk.CTkLabel(
            general_frame,
            text="🔄 Başlatılan: 0",
            font=ctk.CTkFont(size=13)
        )
        self.stats_started_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_success_label = ctk.CTkLabel(
            general_frame,
            text="✅ Başarılı: 0",
            font=ctk.CTkFont(size=13),
            text_color="#00C851"
        )
        self.stats_success_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_failed_label = ctk.CTkLabel(
            general_frame,
            text="❌ Başarısız: 0",
            font=ctk.CTkFont(size=13),
            text_color="#FF4444"
        )
        self.stats_failed_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_active_label = ctk.CTkLabel(
            general_frame,
            text="🟢 Aktif Bağlantı: 0",
            font=ctk.CTkFont(size=13),
            text_color="#00C851"
        )
        self.stats_active_label.pack(anchor="w", padx=15, pady=3)
        
        # Detaylı istatistikler
        detail_frame = ctk.CTkFrame(right_column)
        detail_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        detail_title = ctk.CTkLabel(
            detail_frame,
            text="🔍 Detaylı İstatistikler",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        detail_title.pack(pady=(10, 10))
        
        self.stats_token_label = ctk.CTkLabel(
            detail_frame,
            text="🔑 Token: 0/0",
            font=ctk.CTkFont(size=12)
        )
        self.stats_token_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_channel_label = ctk.CTkLabel(
            detail_frame,
            text="📺 Kanal ID: 0/0",
            font=ctk.CTkFont(size=12)
        )
        self.stats_channel_label.pack(anchor="w", padx=15, pady=3)
        
        self.stats_ws_label = ctk.CTkLabel(
            detail_frame,
            text="🌐 WebSocket: 0/0",
            font=ctk.CTkFont(size=12)
        )
        self.stats_ws_label.pack(anchor="w", padx=15, pady=3)
        
        # IP bilgisi
        ip_frame = ctk.CTkFrame(right_column)
        ip_frame.pack(fill="x", padx=15, pady=(0, 15))
        
        ip_title = ctk.CTkLabel(
            ip_frame,
            text="🌍 IP Bilgisi (Opsiyonel)",
            font=ctk.CTkFont(size=14, weight="bold")
        )
        ip_title.pack(pady=(10, 5))
        
        ip_info_label = ctk.CTkLabel(
            ip_frame,
            text="ℹ️ Sadece bilgi amaçlıdır, bot çalışması için gerekli değil",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        )
        ip_info_label.pack(pady=(0, 5))
        
        self.ip_label = ctk.CTkLabel(
            ip_frame,
            text="🔍 IP alınıyor...",
            font=ctk.CTkFont(size=12)
        )
        self.ip_label.pack(anchor="w", padx=15, pady=3)
        
        # IP listesi
        ip_list_frame = ctk.CTkFrame(right_column)
        ip_list_frame.pack(fill="both", expand=True, padx=15, pady=(0, 15))
        
        ip_list_title = ctk.CTkLabel(
            ip_list_frame,
            text="📋 Kullanılan IP Adresleri",
            font=ctk.CTkFont(size=12, weight="bold")
        )
        ip_list_title.pack(pady=(10, 5))
        
        ip_list_info = ctk.CTkLabel(
            ip_list_frame,
            text="ℹ️ Proxy kullanılırsa farklı IP'ler gösterilir",
            font=ctk.CTkFont(size=9),
            text_color="gray"
        )
        ip_list_info.pack(pady=(0, 5))
        
        self.ip_list_text = ctk.CTkTextbox(
            ip_list_frame,
            font=ctk.CTkFont(size=10, family="Consolas"),
            height=120
        )
        self.ip_list_text.pack(fill="both", expand=True, padx=10, pady=(0, 10))
        
        # IP'yi al
        threading.Thread(target=self.fetch_ip, daemon=True).start()
    
    def fetch_ip(self):
        """IP adresini al ve göster (opsiyonel)"""
        try:
            ip = self.get_public_ip()
            if not self._is_destroyed:
                try:
                    self.after(0, lambda: self.ip_label.configure(text=f"🌍 Public IP: {ip}"))
                except:
                    pass
        except:
            if not self._is_destroyed:
                try:
                    self.after(0, lambda: self.ip_label.configure(text="🌍 IP: Gizli (opsiyonel)"))
                except:
                    pass
    
    def update_timer(self):
        """Zamanlayıcıyı güncelle"""
        if self._is_destroyed:
            return
        if self.is_running and self.start_time:
            elapsed = datetime.now() - self.start_time
            hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
            minutes, seconds = divmod(remainder, 60)
            self.timer_label.configure(text=f"⏱️ Çalışma Süresi: {hours:02d}:{minutes:02d}:{seconds:02d}")
            
            if self.duration_minutes > 0:
                remaining = self.duration_minutes * 60 - int(elapsed.total_seconds())
                if remaining > 0:
                    h, r = divmod(remaining, 3600)
                    m, s = divmod(r, 60)
                    self.remaining_label.configure(text=f"⏳ Kalan Süre: {h:02d}:{m:02d}:{s:02d}")
                else:
                    self.remaining_label.configure(text="⏳ Süre Doldu!", text_color="#FF4444")
                    self.stop_bot()
        elif self.is_running and not self.start_time:
            # Twitch bot için zamanlayıcı hemen başlasın
            if self.platform == "twitch":
                if self.start_time is None:
                    self.start_time = datetime.now()
                elapsed = datetime.now() - self.start_time
                hours, remainder = divmod(int(elapsed.total_seconds()), 3600)
                minutes, seconds = divmod(remainder, 60)
                self.timer_label.configure(text=f"⏱️ Çalışma Süresi: {hours:02d}:{minutes:02d}:{seconds:02d}")
                
                if self.duration_minutes > 0:
                    remaining = self.duration_minutes * 60 - int(elapsed.total_seconds())
                    if remaining > 0:
                        h, r = divmod(remaining, 3600)
                        m, s = divmod(r, 60)
                        self.remaining_label.configure(text=f"⏳ Kalan Süre: {h:02d}:{m:02d}:{s:02d}")
                    else:
                        self.remaining_label.configure(text="⏳ Süre Doldu!", text_color="#FF4444")
                        self.stop_bot()
                else:
                    self.remaining_label.configure(text="⏳ Süresiz")
                return
            
            # Kick bot için normal akış
            if self.workers_started >= self.total_workers and self.total_workers > 0:
                self.timer_label.configure(text=f"⏱️ Tüm worker'lar başlatıldı ({self.total_workers}), zamanlayıcı başlayacak...")
            else:
                self.timer_label.configure(text=f"⏱️ Worker'lar başlatılıyor... ({self.workers_started}/{self.total_workers})")
            if self.duration_minutes > 0:
                self.remaining_label.configure(text=f"⏳ Süre: {self.duration_minutes} dk (tüm worker'lar başlatıldıktan sonra başlayacak)")
            else:
                self.remaining_label.configure(text="⏳ Süresiz")
        
        # Tahmini bitiş zamanı hesapla (son 15 saniyenin ortalamasına göre - daha hassas)
        if self.is_running and self.progress_start_time and self.target_views > 0:
            success_count = self.stats['success']
            current_time = datetime.now()
            
            # Eski kayıtları temizle (15 saniyeden eski - daha kısa pencere)
            self.success_history = [(t, c) for t, c in self.success_history 
                                   if (current_time - t).total_seconds() <= 15]
            
            if success_count > 0 and len(self.success_history) >= 2:
                # Son 15 saniyedeki artışı hesapla
                # En eski ve en yeni kayıtları al
                oldest_time, oldest_count = self.success_history[0]
                newest_time, newest_count = self.success_history[-1]
                time_diff = (newest_time - oldest_time).total_seconds()
                
                if time_diff >= 3:  # En az 3 saniye geçmiş olmalı
                    count_diff = newest_count - oldest_count
                    if count_diff > 0:
                        rate = count_diff / time_diff  # başarılı bağlantı/saniye
                        remaining = self.target_views - success_count
                        if remaining > 0 and rate > 0:
                            eta_seconds = remaining / rate
                            # Maksimum 2 saat göster (çok uzun süreler için)
                            if eta_seconds > 7200:
                                self.eta_progress_label.configure(text="⏰ Tahmini: >2 saat")
                            else:
                                eta_time = current_time + timedelta(seconds=int(eta_seconds))
                                # Dakika ve saniye formatında göster
                                minutes = int(eta_seconds // 60)
                                seconds = int(eta_seconds % 60)
                                if minutes > 0:
                                    self.eta_progress_label.configure(text=f"⏰ Tahmini: {minutes}dk {seconds}sn")
                                else:
                                    self.eta_progress_label.configure(text=f"⏰ Tahmini: {seconds}sn")
                        else:
                            self.eta_progress_label.configure(text="⏰ Hedefe ulaşıldı!")
                    else:
                        self.eta_progress_label.configure(text="⏰ Hesaplanıyor...")
                else:
                    self.eta_progress_label.configure(text="⏰ Hesaplanıyor...")
            elif success_count > 0:
                # Henüz yeterli veri yok, genel hızı kullan
                elapsed = (current_time - self.progress_start_time).total_seconds()
                if elapsed > 5:
                    rate = success_count / elapsed
                    remaining = self.target_views - success_count
                    if remaining > 0 and rate > 0:
                        eta_seconds = remaining / rate
                        if eta_seconds > 7200:
                            self.eta_progress_label.configure(text="⏰ Tahmini: >2 saat")
                        else:
                            minutes = int(eta_seconds // 60)
                            seconds = int(eta_seconds % 60)
                            if minutes > 0:
                                self.eta_progress_label.configure(text=f"⏰ Tahmini: {minutes}dk {seconds}sn")
                            else:
                                self.eta_progress_label.configure(text=f"⏰ Tahmini: {seconds}sn")
                    else:
                        self.eta_progress_label.configure(text="⏰ Hesaplanıyor...")
                else:
                    self.eta_progress_label.configure(text="⏰ Hesaplanıyor...")
            else:
                self.eta_progress_label.configure(text="⏰ Hesaplanıyor...")
        else:
            self.eta_progress_label.configure(text="⏰ Tahmini: -")
        
        if not self._is_destroyed:
            try:
                self.after(1000, self.update_timer)
            except:
                pass
    
    def check_queue(self):
        """Mesaj kuyruğunu kontrol et ve log'la"""
        try:
            count = 0
            while count < 10:
                try:
                    message = self.message_queue.get_nowait()
                    self.log_direct(message)
                    count += 1
                except queue.Empty:
                    break
        except Exception as e:
            print(f"DEBUG: Queue kontrol hatası: {e}")
        finally:
            if not self._is_destroyed:
                try:
                    self.after(50, self.check_queue)
                except:
                    pass
    
    def log_direct(self, message):
        """Direkt log yaz"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        log_message = f"[{timestamp}] {message}\n"
        self.log_text.insert("end", log_message)
        self.log_text.see("end")
        
        # IP adreslerini tespit et
        if "Worker" in message and "başarılı" in message.lower():
            # IP'yi log'dan çıkarmaya çalış (eğer varsa)
            # Şimdilik sadece başarılı bağlantıları sayıyoruz
            pass
    
    def status_callback(self, message):
        """Worker durum güncellemesi"""
        print(f"DEBUG: Callback çağrıldı: {message}")
        
        msg_str = str(message)
        
        # Twitch bot için özel istatistik güncellemeleri
        if self.platform == "twitch":
            if "izleyici gönderildi" in msg_str.lower() and "✅" in msg_str:
                # Başarılı izleyici gönderildi - progress_callback zaten çağrılıyor
                pass
            elif "url kutusu bulunamadı" in msg_str.lower() or "gönderilemedi" in msg_str.lower():
                # Başarısız izleyici
                self.stats['failed'] = self.stats.get('failed', 0) + 1
                self.update_stats()
            elif "ilerleme:" in msg_str.lower() and "📊" in msg_str:
                # İlerleme özeti - istatistikleri güncelle
                try:
                    # "📊 İlerleme: 5/100 başarılı" formatından sayıları çıkar
                    parts = msg_str.split(":")
                    if len(parts) >= 2:
                        numbers = parts[1].strip().split("/")
                        if len(numbers) >= 2:
                            success = int(numbers[0].strip())
                            total = int(numbers[1].split()[0].strip())
                            self.stats['success'] = success
                            self.stats['started'] = success
                            self.update_stats()
                except:
                    pass
        
        try:
            self.message_queue.put(msg_str, block=False)
        except:
            pass
        
        def add_to_log():
            if self._is_destroyed:
                return
            try:
                self.log_direct(msg_str)
            except:
                pass
        if not self._is_destroyed:
            try:
                self.after(0, add_to_log)
            except:
                pass
        
        # İstatistikleri güncelle
        msg = str(message).lower()
        try:
            if "worker" in msg and "başlatılıyor" in msg:
                self.stats['started'] += 1
                self.update_stats()
            elif "websocket bağlantısı başarılı" in msg:
                self.stats['success'] += 1
                self.stats['active'] += 1
                self.stats['websocket_success'] += 1
                # Başarılı bağlantı zamanını kaydet (tahmini bitiş için)
                self.success_history.append((datetime.now(), self.stats['success']))
                self.update_stats()
                # İlerlemeyi gerçek başarılı bağlantılara göre güncelle
                # Not: success_count = toplam başarılı bağlantı sayısı (50 bin olana kadar devam etmeli)
                self.update_progress(self.stats['success'], self.target_views)
            elif "handshake gönderildi" in msg:
                # Handshake gönderildi = bağlantı aktif (sadece bir kez say)
                if self.stats['active'] < self.stats['success']:
                    self.stats['active'] = self.stats['success']
                self.update_stats()
            elif "token başarıyla alındı" in msg or "✅ token" in msg:
                self.stats['token_success'] += 1
                self.update_stats()
            elif "token alınamadı" in msg or "❌ token" in msg:
                self.stats['token_failed'] += 1
                self.stats['failed'] += 1
                self.update_stats()
            elif "kanal id başarıyla alındı" in msg or "kanal id alındı" in msg or ("✅ worker" in msg and "kanal id" in msg):
                self.stats['channel_success'] += 1
                self.update_stats()
            elif "kanal id alınamadı" in msg or "kanal bulunamadı" in msg or ("❌ worker" in msg and "kanal" in msg):
                self.stats['channel_failed'] += 1
                self.stats['failed'] += 1
                self.update_stats()
            elif "websocket hata" in msg or "websocket bağlantı hatası" in msg or ("durduruldu" in msg and "bağlantı kapatılıyor" in msg) or "bağlantı kapatıldı" in msg or "rate limit" in msg:
                self.stats['websocket_failed'] += 1
                self.stats['failed'] += 1
                if self.stats['active'] > 0:
                    self.stats['active'] -= 1
                self.update_stats()
            elif "ping gönderildi" in msg:
                # Ping gönderildi = bağlantı hala aktif (aktif sayısını güncelle)
                # Aktif bağlantı sayısı = başarılı bağlantılar - kapanan bağlantılar
                # Burada sadece kontrol ediyoruz, aktif sayısını başarılı sayısına eşitle
                if self.stats['active'] < self.stats['success']:
                    self.stats['active'] = min(self.stats['success'], self.stats['active'] + 1)
                self.update_stats()
        except Exception as e:
            print(f"DEBUG: İstatistik güncelleme hatası: {e}")
    
    def _update_twitch_active_connections(self):
        """Twitch bot için aktif bağlantı sayısını güncelle (thread-safe)"""
        if self.platform == "twitch" and hasattr(self, 'twitch_bot') and self.twitch_bot:
            try:
                # Driver kontrolünü thread-safe yap
                driver = self.twitch_bot.driver
                if driver:
                    # UI thread'inde değil, ayrı thread'de çalıştır
                    def get_tabs():
                        try:
                            return len(driver.window_handles)
                        except:
                            return 0
                    
                    # Thread-safe şekilde sekme sayısını al
                    import concurrent.futures
                    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
                        future = executor.submit(get_tabs)
                        try:
                            active_tabs = future.result(timeout=0.5)
                            self.stats['active'] = active_tabs
                        except:
                            pass
            except:
                pass
    
    def update_stats(self):
        """İstatistikleri UI'da güncelle (thread-safe)"""
        if self._is_destroyed:
            return
        def update():
            if self._is_destroyed:
                return
            try:
                self.stats_total_label.configure(text=f"📦 Toplam: {self.stats['total']}")
                self.stats_started_label.configure(text=f"🔄 Başlatılan: {self.stats['started']}")
                self.stats_success_label.configure(text=f"✅ Başarılı: {self.stats['success']}")
                self.stats_failed_label.configure(text=f"❌ Başarısız: {self.stats['failed']}")
                self.stats_active_label.configure(text=f"🟢 Aktif Bağlantı: {self.stats['active']}")
                
                # Twitch bot için detaylı istatistikleri farklı göster
                if self.platform == "twitch":
                    self.stats_token_label.configure(text=f"🔑 Token: N/A (Twitch bot)")
                    self.stats_channel_label.configure(text=f"📺 Kanal ID: N/A (Twitch bot)")
                    self.stats_ws_label.configure(text=f"🌐 WebSocket: N/A (Twitch bot)")
                else:
                    # Kick bot için normal istatistikler
                    token_total = self.stats['token_success'] + self.stats['token_failed']
                    if token_total > 0:
                        self.stats_token_label.configure(text=f"🔑 Token: {self.stats['token_success']}/{token_total} ({self.stats['token_success']*100//token_total}%)")
                    else:
                        self.stats_token_label.configure(text=f"🔑 Token: 0/0")
                    
                    channel_total = self.stats['channel_success'] + self.stats['channel_failed']
                    if channel_total > 0:
                        self.stats_channel_label.configure(text=f"📺 Kanal ID: {self.stats['channel_success']}/{channel_total} ({self.stats['channel_success']*100//channel_total}%)")
                    else:
                        self.stats_channel_label.configure(text=f"📺 Kanal ID: 0/0")
                    
                    ws_total = self.stats['websocket_success'] + self.stats['websocket_failed']
                    if ws_total > 0:
                        self.stats_ws_label.configure(text=f"🌐 WebSocket: {self.stats['websocket_success']}/{ws_total} ({self.stats['websocket_success']*100//ws_total}%)")
                    else:
                        self.stats_ws_label.configure(text=f"🌐 WebSocket: 0/0")
            except Exception as e:
                print(f"DEBUG: UI güncelleme hatası: {e}")
        
        # UI güncellemesini thread-safe yap
        if not self._is_destroyed:
            try:
                self.after(0, update)
            except:
                pass
        
        # IP listesi güncelle
        def update_ip_list():
            if self._is_destroyed:
                return
            unique_ips = len(self.stats['ips'])
            if unique_ips > 0:
                # IP listesini göster
                ip_list = "\n".join(sorted(list(self.stats['ips'])))
                if unique_ips == 1:
                    ip_list += "\n\nℹ️ Tüm bağlantılar bu IP'den geliyor"
                else:
                    ip_list += f"\n\nℹ️ {unique_ips} farklı IP kullanılıyor"
                self.ip_list_text.delete("1.0", "end")
                self.ip_list_text.insert("1.0", ip_list)
            else:
                self.ip_list_text.delete("1.0", "end")
                self.ip_list_text.insert("1.0", "Henüz IP tespit edilmedi...")
        
        if not self._is_destroyed:
            try:
                self.after(0, update_ip_list)
            except:
                pass
    
    def start_bot(self):
        """Botu başlat"""
        if self.is_running:
            return
        
        channel = self.channel_entry.get().strip()
        if not channel:
            self.log_direct("❌ Hata: Kanal adı giriniz!")
            return
        
        try:
            total_views = int(self.views_entry.get().strip())
            if total_views <= 0:
                raise ValueError
        except ValueError:
            self.log_direct("❌ Hata: Geçerli bir izleyici sayısı giriniz!")
            return
        
        # Twitch bot için farklı akış
        if self.platform == "twitch":
            self.start_twitch_bot(channel, total_views)
            return
        
        # Kick bot için normal akış
        try:
            threads = int(self.threads_entry.get().strip())
            if threads <= 0:
                raise ValueError
        except ValueError:
            self.log_direct("❌ Hata: Geçerli bir thread sayısı giriniz!")
            return
        
        try:
            self.duration_minutes = int(self.duration_entry.get().strip())
            if self.duration_minutes < 0:
                raise ValueError
        except ValueError:
            self.log_direct("❌ Hata: Geçerli bir süre giriniz!")
            return
        
        self.is_running = True
        self.start_time = datetime.now()  # Bot başlangıç zamanı
        self.progress_start_time = datetime.now()  # İlerleme başlangıç zamanı
        self.timer_started = True  # Zamanlayıcı hemen başlat
        self.target_views = total_views  # Hedef izleyici sayısı
        self.current_progress = 0
        self.total_views = total_views
        self.success_history = []  # Başarılı bağlantı geçmişini temizle
        
        # Süre ayarı varsa timer başlat
        if self.duration_minutes > 0:
            def stop_after_duration():
                if self.is_running:
                    self.message_queue.put(f"⏰ {self.duration_minutes} dakika doldu, bot durduruluyor...")
                    self.stop_bot()
            self.stop_timer = threading.Timer(self.duration_minutes * 60, stop_after_duration)
            self.stop_timer.start()
            self.log_direct(f"⏱️ {self.duration_minutes} dakikalık zamanlayıcı başlatıldı!")
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.progress_bar.set(0)
        self.progress_label.configure(text="0 / 0")
        self.log_text.delete("1.0", "end")
        
        # İstatistikleri sıfırla
        self.stats = {
            'total': total_views,
            'started': 0,
            'success': 0,
            'failed': 0,
            'active': 0,
            'token_success': 0,
            'token_failed': 0,
            'channel_success': 0,
            'channel_failed': 0,
            'websocket_success': 0,
            'websocket_failed': 0,
            'ips': set()
        }
        self.update_stats()
        
        # Proxy listesini al
        proxy_list = []
        proxy_text_content = self.proxy_text.get("1.0", "end-1c").strip()
        if proxy_text_content:
            proxy_lines = [p.strip() for p in proxy_text_content.split("\n") if p.strip()]
            # Proxy formatını kontrol et (ip:port)
            valid_proxies = []
            for proxy in proxy_lines:
                if ":" in proxy:
                    # Port numarasını kontrol et
                    parts = proxy.split(":")
                    if len(parts) == 2:
                        try:
                            port = int(parts[1])
                            if 1 <= port <= 65535:
                                valid_proxies.append(proxy)
                            else:
                                self.log_direct(f"⚠️ Geçersiz port: {proxy} (port 1-65535 arası olmalı)")
                        except ValueError:
                            self.log_direct(f"⚠️ Geçersiz port formatı: {proxy}")
                    else:
                        self.log_direct(f"⚠️ Geçersiz proxy formatı: {proxy} (ip:port olmalı)")
                else:
                    # Port yoksa varsayılan port ekle (8080)
                    try:
                        # Sadece IP ise varsayılan port ekle
                        valid_proxies.append(f"{proxy}:8080")
                        self.log_direct(f"ℹ️  Port belirtilmemiş, varsayılan port eklendi: {proxy}:8080")
                    except:
                        self.log_direct(f"⚠️ Geçersiz proxy formatı: {proxy} (ip:port olmalı)")
            proxy_list = valid_proxies
            if proxy_list:
                self.log_direct(f"🌐 {len(proxy_list)} proxy yüklendi")
                self.log_direct(f"✅ Proxy desteği aktif - farklı IP'ler kullanılacak")
            else:
                self.log_direct(f"⚠️ Geçerli proxy bulunamadı, kendi IP kullanılacak")
        
        self.log_direct(f"✅ Bot başlatılıyor...")
        self.log_direct(f"📺 Kanal: {channel}")
        self.log_direct(f"👥 İzleyici: {total_views}")
        self.log_direct(f"⚙️ Thread: {threads}")
        if proxy_list:
            self.log_direct(f"🌐 Proxy: {len(proxy_list)} adet (farklı IP'ler kullanılacak)")
        else:
            self.log_direct(f"🌐 Proxy: Yok (kendi IP kullanılacak)")
        if self.duration_minutes > 0:
            self.log_direct(f"⏱️ Süre: {self.duration_minutes} dakika")
        else:
            self.log_direct(f"⏱️ Süre: Süresiz")
        self.log_direct("─" * 50)
        
        # Süre ayarı kaydedildi, ilerleme tamamlanınca başlatılacak
        # Timer başlatma kodu update_progress'te olacak
        
        # Durdur event'i oluştur
        self.stop_event = threading.Event()
        
        # IP callback fonksiyonu
        def ip_callback(ip):
            """IP adresini kaydet"""
            if ip:
                self.stats['ips'].add(ip)
                self.update_stats()
        
        # Bot'u ayrı bir thread'de çalıştır
        def run_async():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            self.bot_loop = loop  # Loop referansını sakla
            try:
                self.message_queue.put("🔄 Asenkron işlem başlatılıyor...")
                self.message_queue.put("🔍 main.py'deki kod kullanılıyor...")
                
                # stop_event'i asyncio event'e çevir
                async_stop_event = asyncio.Event()
                
                def check_stop():
                    if self.stop_event.is_set():
                        loop.call_soon_threadsafe(async_stop_event.set)
                
                # Thread'de stop_event'i kontrol et
                def monitor_stop():
                    while self.is_running:
                        if self.stop_event.is_set():
                            loop.call_soon_threadsafe(async_stop_event.set)
                            break
                        threading.Event().wait(0.5)
                
                stop_monitor = threading.Thread(target=monitor_stop, daemon=True)
                stop_monitor.start()
                
                # Public IP'yi de ekle
                try:
                    public_ip = self.get_public_ip()
                    if public_ip and public_ip != "Bilinmiyor":
                        self.stats['ips'].add(public_ip)
                except:
                    pass
                
                loop.run_until_complete(
                    run_bot(
                        channel,
                        total_views,
                        threads,
                        progress_callback=self.update_progress,
                        status_callback=self.status_callback,
                        stop_event=async_stop_event,
                        ip_callback=ip_callback,
                        proxy_list=proxy_list
                    )
                )
                if not self._is_destroyed:
                    try:
                        self.after(0, self.on_bot_complete)
                    except:
                        pass
            except Exception as e:
                import traceback
                error_msg = f"❌ Kritik Hata: {str(e)}\n{traceback.format_exc()}"
                self.message_queue.put(error_msg)
                if not self._is_destroyed:
                    try:
                        self.after(0, self.on_bot_complete)
                    except:
                        pass
            finally:
                self.bot_loop = None
                loop.close()
        
        bot_thread = threading.Thread(target=run_async, daemon=True)
        bot_thread.start()
        self.update()
    
    def start_twitch_bot(self, channel, total_views):
        """Twitch botunu başlat"""
        try:
            self.duration_minutes = int(self.duration_entry.get().strip())
            if self.duration_minutes < 0:
                self.duration_minutes = 0
        except:
            self.duration_minutes = 0
        
        # Thread sayısını al
        try:
            threads = int(self.threads_entry.get().strip())
            if threads <= 0:
                threads = 50  # Varsayılan değer
        except ValueError:
            threads = 50  # Varsayılan değer
        
        self.is_running = True
        self.start_time = datetime.now()  # Twitch için hemen başlat
        self.target_views = total_views
        self.current_progress = 0
        self.total_views = total_views
        self.timer_started = True  # Timer hemen başlasın
        
        # İstatistikleri sıfırla
        self.stats = {
            'total': total_views,
            'started': 0,
            'success': 0,
            'failed': 0,
            'active': 0,
            'token_success': 0,
            'token_failed': 0,
            'channel_success': 0,
            'channel_failed': 0,
            'websocket_success': 0,
            'websocket_failed': 0,
            'ips': set()
        }
        self.update_stats()
        
        self.start_button.configure(state="disabled")
        self.stop_button.configure(state="normal")
        self.progress_bar.set(0)
        self.progress_label.configure(text=f"0 / {total_views}")
        
        # Proxy ayarları - Twitch bot için IP:port formatındaki proxy'leri kullan
        proxy_text_content = self.proxy_text.get("1.0", "end-1c").strip()
        proxy_list = []
        if proxy_text_content:
            proxy_list = [p.strip() for p in proxy_text_content.split('\n') if p.strip()]
        
        # Twitch bot'u başlat (WebSocket/HTTP tabanlı - Chrome kullanmıyor)
        try:
            import asyncio
            from twitch_main import run_bot as run_twitch_bot
        except ImportError as e:
            error_msg = f"❌ Twitch bot modülü yüklenemedi: {str(e)}\n"
            error_msg += "💡 Lütfen gerekli kütüphanelerin yüklü olduğundan emin olun."
            self.log_direct(error_msg)
            self.is_running = False
            self.start_button.configure(state="normal")
            self.stop_button.configure(state="disabled")
            return
        
        self.stop_event = threading.Event()
        
        # Asyncio loop'u başlat
        def run_twitch():
            loop = None
            try:
                # Yeni event loop oluştur
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                self.bot_loop = loop  # Loop referansını sakla (stop için)
                
                # IP callback
                def ip_callback(ip):
                    if ip and not self._is_destroyed:
                        try:
                            self.after(0, lambda: self.stats['ips'].add(ip))
                            self.after(0, self.update_stats)
                        except:
                            pass
                
                # stop_event'i asyncio event'e çevir
                async_stop_event = asyncio.Event()
                
                def check_stop():
                    if self.stop_event and self.stop_event.is_set():
                        loop.call_soon_threadsafe(async_stop_event.set)
                
                # Thread'de stop_event'i kontrol et
                def monitor_stop():
                    while self.is_running:
                        if self.stop_event and self.stop_event.is_set():
                            if loop and not loop.is_closed():
                                loop.call_soon_threadsafe(async_stop_event.set)
                            break
                        threading.Event().wait(0.5)
                
                stop_monitor = threading.Thread(target=monitor_stop, daemon=True)
                stop_monitor.start()
                
                # Bot'u çalıştır (threads değişkeni closure ile erişilebilir)
                loop.run_until_complete(run_twitch_bot(
                    channel=channel,
                    total_views=total_views,
                    threads=threads,  # start_twitch_bot fonksiyonundan alınan threads
                    progress_callback=self.update_progress,
                    status_callback=self.status_callback,
                    stop_event=async_stop_event,  # Asyncio event kullan
                    ip_callback=ip_callback,
                    proxy_list=proxy_list if proxy_list else None
                ))
                
                # Bot tamamlandı
                if not self._is_destroyed:
                    try:
                        self.after(0, self.on_bot_complete)
                    except:
                        pass
            except Exception as e:
                import traceback
                error_msg = f"❌ Twitch bot hatası: {str(e)}\n{traceback.format_exc()}"
                self.log_direct(error_msg)
                self.is_running = False
                if not self._is_destroyed:
                    try:
                        self.after(0, self.on_bot_complete)
                    except:
                        pass
            finally:
                # Loop'u temizle
                if loop and not loop.is_closed():
                    try:
                        # Tüm task'ları iptal et
                        tasks = [t for t in asyncio.all_tasks(loop) if not t.done()]
                        for task in tasks:
                            task.cancel()
                        if tasks:
                            loop.run_until_complete(asyncio.gather(*tasks, return_exceptions=True))
                        loop.close()
                    except:
                        pass
                self.bot_loop = None
        
        threading.Thread(target=run_twitch, daemon=True).start()
        
        # Twitch bot için aktif bağlantı sayısını periyodik güncelle (basit ve thread-safe)
        def update_active_loop():
            while self.is_running and self.platform == "twitch":
                try:
                    # WebSocket/HTTP tabanlı bot için aktif bağlantı sayısı stats'tan alınır
                    # stats['active'] zaten güncelleniyor, sadece UI'ı güncelle
                    if not self._is_destroyed:
                        try:
                            # Aktif bağlantı sayısını stats'tan al
                            active_count = self.stats.get('active', 0)
                            self.after(0, lambda: self._update_active_ui(active_count))
                        except:
                            pass
                    time.sleep(2)  # Her 2 saniyede bir güncelle
                except:
                    pass
        
        threading.Thread(target=update_active_loop, daemon=True).start()
        
        self.log_direct(f"🚀 Twitch botu başlatıldı: {channel} kanalına {total_views} izleyici gönderiliyor...")
    
    def _update_active_ui(self, active_count):
        """UI'da aktif bağlantı sayısını güncelle (thread-safe)"""
        if self._is_destroyed:
            return
        try:
            self.stats['active'] = active_count
            self.stats_active_label.configure(text=f"🟢 Aktif Bağlantı: {active_count}")
        except:
            pass
    
    def update_progress(self, current, total):
        """İlerleme çubuğunu güncelle - Başarılı bağlantı sayısına göre"""
        if total > 0:
            # Durdur kontrolü - eğer durdurulduysa ilerlemeyi güncelleme
            if not self.is_running:
                return
            
            # Twitch bot için basit ilerleme
            if self.platform == "twitch":
                progress = min(current / total, 1.0)
                self.progress_bar.set(progress)
                self.progress_label.configure(text=f"Başarılı: {current} / Hedef: {total}")
                self.stats['success'] = current
                self.stats['started'] = current
                
                # Aktif bağlantı sayısını güncelle (Twitch'te sekme sayısı = aktif bağlantı)
                self._update_twitch_active_connections()
                
                self.update_stats()
                return
            
            # current parametresi iki farklı şekilde gelebilir:
            # 1. progress_callback(i + 1, total_views) - worker başlatma sayısı
            # 2. self.update_progress(self.stats['success'], self.target_views) - başarılı bağlantı sayısı
            
            # Eğer current, total_views'den küçük veya eşitse ve total == total_views ise, bu worker başlatma sayısıdır
            # Aksi halde, bu başarılı bağlantı sayısıdır
            if current <= total and total == self.target_views and current > self.stats['success']:
                # Worker başlatma sayısı
                self.workers_started = current
                self.total_workers = total
            else:
                # Başarılı bağlantı sayısı - bu durumda current zaten başarılı bağlantı sayısı
                pass
            
            # Gerçek başarılı bağlantı sayısını kullan (ilerleme çubuğu için)
            success_count = self.stats['success']
            self.current_progress = success_count
            self.total_views = self.target_views if self.target_views > 0 else total
            
            # İlerleme yüzdesi: başarılı / hedef
            if self.total_views > 0:
                progress = min(success_count / self.total_views, 1.0)
            else:
                progress = 0
            
            def update_bar(p=progress):
                if self._is_destroyed:
                    return
                if self.is_running:  # Tekrar kontrol et
                    self.progress_bar.set(p)
            
            def update_label():
                if self._is_destroyed:
                    return
                if not self.is_running:  # Durdur kontrolü
                    return
                    
                self.progress_label.configure(text=f"Başarılı: {success_count} / Hedef: {self.total_views}")
                
                # Hedef sayıya ulaşıldı mı kontrol et (TOPLAM başarılı bağlantılara göre)
                # Not: Aktif bağlantı değil, TOPLAM başarılı bağlantı sayısı kontrol edilmeli
                # Çünkü thread sayısı sınırlı (250), ama toplam 50 bin izleyici göndermek istiyoruz
                # Worker'lar sırayla çalışacak ve her biri bir bağlantı açacak
                if success_count >= self.total_views and self.total_views > 0:
                    if self.is_running:
                        self.message_queue.put(f"✅ Hedef sayıya ulaşıldı! ({self.total_views} başarılı bağlantı)")
                        self.message_queue.put("🛑 Otomatik durduruluyor...")
                        self.stop_bot()
                    return
            
            self.after(0, update_bar)
            self.after(0, update_label)
    
    def stop_bot(self):
        """Botu durdur"""
        if not self.is_running:
            return
        
        # Twitch bot için farklı akış
        if self.platform == "twitch":
            self.message_queue.put("⏹ Durdur butonuna basıldı...")
            self.message_queue.put("🔌 Twitch botu durduruluyor...")
            self.is_running = False
            
            if self.stop_event:
                self.stop_event.set()
            
            # WebSocket/HTTP tabanlı bot için stop_event yeterli
            # Artık Chrome driver yok, sadece stop_event'i set etmek yeterli
            
            # Timer'ı durdur
            if self.stop_timer:
                self.stop_timer.cancel()
                self.stop_timer = None
            
            self.message_queue.put("✅ Twitch botu durduruldu!")
            self.on_bot_complete()
            return
        
        # Kick bot için normal akış
        self.message_queue.put("⏹ Durdur butonuna basıldı...")
        self.message_queue.put("🔌 Tüm WebSocket bağlantıları kapatılıyor...")
        self.message_queue.put("⏸️  Ping gönderme durduruluyor...")
        self.message_queue.put("⏸️  Yeni worker'lar oluşturulmuyor...")
        
        # Önce is_running'i False yap (yeni worker'lar oluşturulmasın)
        self.is_running = False
        
        # Durdur event'ini set et (tüm worker'lar bunu kontrol edecek)
        if self.stop_event:
            self.stop_event.set()
        
        # Asyncio loop'u durdur (eğer varsa)
        if self.bot_loop and self.bot_loop.is_running():
            try:
                # Tüm task'ları iptal et
                tasks = [t for t in asyncio.all_tasks(self.bot_loop) if not t.done()]
                for task in tasks:
                    task.cancel()
                if tasks:
                    self.message_queue.put(f"⏹ {len(tasks)} task iptal edildi")
            except:
                pass
        
        if self.stop_timer:
            self.stop_timer.cancel()
            self.stop_timer = None
        
        # Aktif bağlantı sayısını sıfırla
        self.stats['active'] = 0
        self.update_stats()
        
        self.message_queue.put("✅ Tüm bağlantılar kapatıldı!")
        self.message_queue.put("✅ Ping gönderme durduruldu!")
        self.message_queue.put("✅ Yeni worker'lar oluşturulmuyor!")
        self.message_queue.put("ℹ️  İzleyici sayısı birkaç saniye içinde düşecektir...")
        
        self.on_bot_complete()
    
    def on_bot_complete(self):
        """Bot tamamlandığında çağrılır"""
        self.is_running = False
        self.timer_started = False
        if self.stop_event:
            self.stop_event.clear()  # Event'i temizle
        self.start_button.configure(state="normal")
        self.stop_button.configure(state="disabled")
        self.message_queue.put("✅ Bot işlemi tamamlandı!")
        self.message_queue.put(f"📊 Özet: {self.stats['success']} başarılı, {self.stats['failed']} başarısız")
        self.message_queue.put("ℹ️  WebSocket bağlantıları kapatıldı, izleyici sayısı düşecektir")
    
    def reset_stats(self):
        """Tüm istatistikleri ve input alanlarını sıfırla (thread-safe)"""
        # Eğer bot çalışıyorsa önce durdur
        if self.is_running:
            self.message_queue.put("⏹ Bot çalışıyor, önce durduruluyor...")
            
            # Twitch bot için özel durdurma - artık sadece stop_event yeterli
            if self.platform == "twitch":
                # stop_event'i set et
                if self.stop_event:
                    self.stop_event.set()
                self.is_running = False
            
            self.stop_bot()
            # Durdurma işleminin tamamlanması için kısa bekleme
            if not self._is_destroyed:
                try:
                    self.after(1000, self._reset_after_stop)
                except:
                    pass
            return
        
        self._reset_all()
    
    def _reset_after_stop(self):
        """Bot durduktan sonra sıfırlama yap"""
        if not self.is_running:
            self._reset_all()
        else:
            # Hala çalışıyorsa tekrar dene
            if not self._is_destroyed:
                try:
                    self.after(1000, self._reset_after_stop)
                except:
                    pass
    
    def _reset_all(self):
        """Tüm verileri sıfırla"""
        # İstatistikleri sıfırla
        self.stats = {
            'total': 0,
            'started': 0,
            'success': 0,
            'failed': 0,
            'active': 0,
            'token_success': 0,
            'token_failed': 0,
            'channel_success': 0,
            'channel_failed': 0,
            'websocket_success': 0,
            'websocket_failed': 0,
            'ips': set()
        }
        
        # Input alanlarını sıfırla
        self.channel_entry.delete(0, "end")
        self.views_entry.delete(0, "end")
        self.views_entry.insert(0, "100")
        self.threads_entry.delete(0, "end")
        self.threads_entry.insert(0, "50")
        self.duration_entry.delete(0, "end")
        self.duration_entry.insert(0, "0")
        self.proxy_text.delete("1.0", "end")
        
        # UI'ı sıfırla
        self.progress_bar.set(0)
        self.progress_label.configure(text="Başarılı: 0 / Hedef: 0")
        self.eta_progress_label.configure(text="⏰ Tahmini: -")
        self.log_text.delete("1.0", "end")
        self.success_history = []
        
        # Zamanlayıcıyı sıfırla
        self.start_time = None
        self.progress_start_time = None
        self.timer_started = False
        self.workers_started = 0
        self.total_workers = 0
        self.target_views = 0
        self.current_progress = 0
        self.total_views = 0
        
        # Timer'ı iptal et
        if self.stop_timer:
            self.stop_timer.cancel()
            self.stop_timer = None
        
        # İstatistikleri güncelle
        self.update_stats()
        
        # Timer label'larını sıfırla
        self.timer_label.configure(text="⏱️ Çalışma Süresi: 00:00:00")
        self.remaining_label.configure(text="⏳ Kalan Süre: -")
        
        self.message_queue.put("🔄 Tüm veriler sıfırlandı! (Kanal adı, izleyici sayısı, istatistikler)")
        
        # Windows TCP ayarları hakkında bilgi (opsiyonel)
        self.message_queue.put("💡 İpucu: Daha fazla bağlantı için Windows TCP ayarlarını optimize edebilirsiniz:")
        self.message_queue.put("   - TcpTimedWaitDelay: 30 saniye (varsayılan: 240)")
        self.message_queue.put("   - MaxUserPort: 65534 (varsayılan: 5000)")
        self.message_queue.put("   - Bu ayarlar için yönetici yetkisi ve yeniden başlatma gerekir")

    def destroy(self):
        """Pencereyi kapat ve tüm callback'leri iptal et"""
        self._is_destroyed = True
        # Bot çalışıyorsa durdur
        if self.is_running:
            self.stop_bot()
        super().destroy()
    
    def go_back_to_selector(self):
        """Platform seçim ekranına geri dön"""
        if self.is_running:
            self.log_direct("⚠️ Önce botu durdurun!")
            return
        
        # Mevcut pencereyi kapat
        self.destroy()
        
        # Platform seçim ekranını tekrar aç
        selector = PlatformSelector()
        selector.mainloop()
        
        # Seçilen platforma göre uygulamayı başlat
        if selector.selected_platform:
            if selector.selected_platform == "kick":
                app = KickBotApp(platform="kick")
            else:
                app = KickBotApp(platform="twitch")
            app.mainloop()

if __name__ == "__main__":
    # Platform seçim ekranı
    selector = PlatformSelector()
    selector.mainloop()
    
    # Seçilen platforma göre uygulamayı başlat
    if selector.selected_platform:
        if selector.selected_platform == "kick":
            app = KickBotApp(platform="kick")
        else:
            app = KickBotApp(platform="twitch")
        app.mainloop()
