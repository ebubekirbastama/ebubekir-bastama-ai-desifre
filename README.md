# Ebubekir Bastama AI Deşifre

<p align="center">
  <strong>Windows için yerel yapay zekâ destekli ses ve video deşifre uygulaması</strong><br>
  Whisper tabanlı konuşma tanıma · AMD Vulkan GPU hızlandırma · Otomatik CPU yedekleme
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python 3.10+">
  <img src="https://img.shields.io/badge/Platform-Windows%2064--bit-0078D6?style=for-the-badge&logo=windows&logoColor=white" alt="Windows 64-bit">
  <img src="https://img.shields.io/badge/AI-Whisper-635BFF?style=for-the-badge" alt="Whisper">
  <img src="https://img.shields.io/badge/GPU-AMD%20Vulkan-ED1C24?style=for-the-badge&logo=amd&logoColor=white" alt="AMD Vulkan">
  <img src="https://img.shields.io/badge/Interface-Tkinter-2C3E50?style=for-the-badge" alt="Tkinter">
</p>

## Proje Hakkında

**Ebubekir Bastama AI Deşifre**, ses ve video dosyalarındaki konuşmaları Türkçe metne dönüştürmek için geliştirilmiş, Windows masaüstünde çalışan yerel bir yapay zekâ deşifre uygulamasıdır.

Uygulama, **Whisper / whisper.cpp** tabanlı konuşma tanıma motorunu kullanır. Ses verisi FFmpeg ile işlenmeye hazırlanır; seçilen GGML modeli yerel ortamda çalıştırılır ve deşifre sonucu birden fazla dosya biçiminde kaydedilir.

Projenin öne çıkan yönü, AMD ekran kartlarında Vulkan hızlandırmasını kullanmayı denemesi ve GPU işlemi başarısız olduğunda aynı deşifre görevini otomatik olarak CPU üzerinde yeniden çalıştırabilmesidir. Kullanıcı isterse doğrudan yalnızca CPU modunu da seçebilir.

> **Yerel işleme:** Deşifre çıkarımı yerel Whisper CLI ve yerel model dosyasıyla gerçekleştirilir. Uygulama, ses dosyasını çevrim içi bir transkripsiyon API'sine gönderen bir servis entegrasyonu içermez. İlk kurulumda gerekli motor, Python paketleri ve seçilen model internet üzerinden indirilir.

## Öne Çıkan Özellikler

- **Ses ve video desteği:** Video dosyasından ses kanalını ayırır, ses dosyalarını doğrudan deşifre eder.
- **Türkçe konuşma tanıma:** Whisper motoru Türkçe dil parametresiyle çalıştırılır.
- **AMD Vulkan hızlandırma:** Varsayılan donanım modunda Vulkan destekli GPU ile deşifreyi dener.
- **Otomatik CPU yedekleme:** GPU aşamasında hata oluşursa aynı modelle CPU moduna geçer.
- **Yalnız CPU seçeneği:** GPU kullanmadan deşifre yapılmasını sağlar.
- **Üç Whisper modeli:** Large V3, Large V3 Q5 ve Large V3 Turbo Q5 seçenekleri.
- **Sürükle-bırak:** tkinterdnd2 kullanılabilir durumdaysa dosya pencereye bırakılarak seçilebilir.
- **Klasik dosya seçimi:** Sürükle-bırak kullanılamasa da dosya seçme penceresi kullanılabilir.
- **İlerleme ve durum bilgisi:** İndirme ve deşifre aşamalarındaki durum ile desteklenen ilerleme bilgileri gösterilir.
- **Canlı metin görünümü:** Whisper çıktısındaki zamanlı segmentler işlem sırasında metin alanına aktarılır.
- **Dört çıktı dosyası:** Düz metin, SRT altyazı, zaman kodlu TXT ve JSON.
- **Panoya kopyalama:** Tamamlanan deşifre metni tek tuşla kopyalanabilir.
- **Çıktı klasörünü açma:** Sonuçların kaydedildiği klasör uygulama içinden açılabilir.
- **İşlemi durdurma:** Devam eden alt süreç sonlandırılarak deşifre iptal edilebilir.
- **Otomatik ilk kurulum:** Gerekli Python paketleri, Vulkan motoru ve seçilen model ihtiyaç duyulduğunda indirilir.
- **SHA-256 doğrulaması:** İndirilen motor ve model dosyaları sabit SHA-256 değerleriyle kontrol edilir.

## Teknoloji Altyapısı

| Bileşen | Kullanılan teknoloji / yöntem |
|---|---|
| Programlama dili | Python 3.10 veya üzeri |
| Masaüstü arayüzü | Tkinter ve ttk |
| Sürükle-bırak | tkinterdnd2 |
| Görsel işleme | Pillow |
| FFmpeg erişimi | Sistem FFmpeg'i veya imageio-ffmpeg |
| Konuşma tanıma | Whisper / whisper.cpp CLI |
| Model biçimi | GGML |
| GPU hesaplama | Vulkan |
| AMD GPU yolu | Vulkan destekli whisper.cpp Windows derlemesi |
| CPU yolu | whisper-cli CPU modu (`-ng`) |
| İş parçacığı | Python threading ve queue |
| İndirme | Python urllib |
| Bütünlük kontrolü | SHA-256 |
| Çıktı biçimleri | TXT, SRT ve JSON |

### Kullanılan Whisper modelleri

| Arayüzdeki model adı | Model dosyası | Kullanım amacı |
|---|---|---|
| Large V3 — en yüksek kalite | `ggml-large-v3.bin` | Kalite öncelikli deşifre |
| Large V3 Q5 — daha az VRAM | `ggml-large-v3-q5_0.bin` | Daha düşük bellek ihtiyacı hedefleyen quantized model |
| Large V3 Turbo Q5 — hızlı | `ggml-large-v3-turbo-q5_0.bin` | Daha hızlı işlem hedefleyen Turbo Q5 modeli |

Model dosyaları `ggerganov/whisper.cpp` Hugging Face deposundan indirilir. Her model için kaynak kodda tanımlanmış SHA-256 özeti kontrol edilir. Doğrulama başarısız olursa model kullanılmaz.

**Model seçimi için genel yaklaşım:**
- Bellek ve kalite önceliğiniz varsa Large V3 seçeneğini değerlendirin.
- Daha düşük VRAM kullanımı hedefleniyorsa Large V3 Q5 seçeneğini değerlendirin.
- İşlem hızını önceliklendiriyorsanız Large V3 Turbo Q5 seçeneğini değerlendirin.

Gerçek hız; ses süresi, işlemci, ekran kartı, sürücü, model ve sistem belleğine bağlıdır.

## Sistem Gereksinimleri

### Zorunlu gereksinimler

- Windows 64-bit
- Python 3.10 veya üzeri
- Python kurulumunda Tk desteği (Tkinter)
- İlk kurulum ve model indirmeleri için internet bağlantısı
- Deşifre edilecek dosyada erişilebilir bir ses kanalı

### GPU ile kullanım

- AMD Vulkan destekli ekran kartı ve uyumlu grafik sürücüsü gerekir.
- Arayüzde AMD Vulkan modu varsayılan olarak seçilidir.
- Vulkan desteği veya GPU çalışma koşulları uygun değilse uygulama CPU moduna geri döner.
- GPU seçeneği, her AMD ekran kartında aynı performansın veya sorunsuz çalışmanın garanti edildiği anlamına gelmez.

### CPU ile kullanım

GPU kullanmak istemeyen veya Vulkan tarafında sorun yaşayan kullanıcılar **Yalnız CPU** seçeneğini seçebilir. CPU üzerinde deşifre mümkündür; ancak işlem süresi GPU kullanımına göre daha uzun olabilir.

## Kurulum

### 1. Depoyu indirin

~~~bash
git clone https://github.com/ebubekirbastama/ebubekir-bastama-ai-desifre.git
cd ebubekir-bastama-ai-desifre
~~~

### 2. Python sürümünü kontrol edin

~~~bash
python --version
~~~

Python sürümü 3.10 veya daha yeni olmalıdır. Windows Python kurulumunda Tcl/Tk bileşenlerinin de bulunması gerekir.

### 3. Uygulamayı başlatın

Ana Python dosyası: **`Ebubekir_Bastama_AI_Desifre.py`**

~~~bash
python Ebubekir_Bastama_AI_Desifre.py
~~~

### 4. Otomatik bağımlılık kurulumu

Program açılışta aşağıdaki Python modüllerini kontrol eder:

- `tkinterdnd2`
- `imageio-ffmpeg`
- `Pillow`

Bu modüllerden biri eksikse uygulama, kullanıcı profilindeki ayrı bir sanal Python ortamını hazırlar ve gerekli paketleri bu ortama yükler. Ardından uygulamayı bu ortamın Python yorumlayıcısıyla yeniden başlatır.

Bu yöntem, sistem Python ortamına paketleri global olarak yüklemek yerine uygulamaya özel bir ortam kullanır. Otomatik kurulum için internet bağlantısı ve paket deposuna erişim gerekir.

> Python'un Tkinter/Tk bileşeni standart Python dağıtımında bulunmalıdır. Otomatik paket kurulumu Tkinter'ın kendisini kurmaz.

## Kullanım

### 1. Ses veya video dosyası seçin

Uygulamayı açtıktan sonra **Dosya seç** düğmesine basarak dosyanızı seçin veya sürükle-bırak desteği etkinse dosyayı pencereye bırakın. Dosya seçildiğinde deşifre iş akışı otomatik başlar.

### 2. Modeli belirleyin

Yapay zekâ modeli listesinden ihtiyacınıza uygun modeli seçin:

- Large V3
- Large V3 Q5
- Large V3 Turbo Q5

Model seçimi işlem başlamadan önce yapılmalıdır. İşlem sürerken model ve donanım seçim alanları devre dışı bırakılır.

### 3. Donanım modunu belirleyin

**AMD Vulkan (otomatik CPU yedek)**
- Önce Vulkan GPU yolunu dener.
- GPU işlemi başarısız olursa aynı modelle CPU modunu dener.
- CPU yedekleme aşaması GPU'ya göre daha yavaş olabilir.

**Yalnız CPU**
- Vulkan GPU yolunu kullanmaz.
- Whisper CLI, CPU modu parametresiyle çalıştırılır.

### 4. Deşifreyi takip edin

Arayüzde işlem aşamaları, durum mesajları ve uygun olduğunda yüzde ilerlemesi gösterilir. Whisper tarafından üretilen zamanlı metin satırları deşifre alanına aktarılır.

### 5. Sonuçları alın

İşlem tamamlandığında:
- Deşifre metnini arayüzden okuyabilirsiniz.
- **Metni kopyala** düğmesiyle metni panoya alabilirsiniz.
- **Çıktı klasörü** düğmesiyle kaydedilen dosyaların bulunduğu klasörü açabilirsiniz.

## Desteklenen Dosya Uzantıları

Kaynak kodunda tanımlı dosya uzantıları:

| Tür | Uzantılar |
|---|---|
| Video | `.mp4`, `.mkv`, `.mov`, `.avi`, `.webm`, `.m4v`, `.mpeg`, `.mpg`, `.ts`, `.wmv` |
| Ses | `.mp3`, `.wav`, `.flac`, `.aac`, `.m4a`, `.ogg`, `.opus`, `.wma` |

Uzantının listede bulunması, dosyanın her durumda sorunsuz çözümleneceği anlamına gelmez. Dosyanın FFmpeg tarafından okunabilmesi ve en az bir ses kanalı içermesi gerekir. Ses kanalı bulunmayan video dosyaları deşifre edilemez.

## Deşifre İş Akışı

Uygulamanın kaynak kodundaki işlem sırası şöyledir:

1. Dosya yolu ve uzantısı kontrol edilir.
2. Gerekli whisper.cpp Vulkan motoru yerel önbellekte aranır.
3. Motor bulunmuyorsa indirilir, SHA-256 özeti doğrulanır ve gerekli CLI/DLL dosyaları ayıklanır.
4. Seçilen GGML modeli yerel konumlarda aranır; bulunamazsa indirilir ve SHA-256 kontrolünden geçirilir.
5. FFmpeg ile kaynağın ilk ses akışı alınır.
6. Ses, mono kanal ve 16 kHz örnekleme hızında PCM S16LE WAV biçimine dönüştürülür.
7. Whisper CLI Türkçe dil parametresiyle çalıştırılır ve SRT çıktısı üretilir.
8. Varsayılan modda GPU aşaması başarısız olursa CPU denemesi yapılır.
9. SRT segmentleri ayrıştırılır ve TXT, SRT, zaman kodlu TXT ve JSON dosyaları hazırlanır.
10. Sonuç klasörü kaynak dosyanın bulunduğu dizinde oluşturulur.

Whisper CLI çağrısında kaynak kodunda tanımlı temel parametreler; Türkçe dil seçimi (`-l tr`), dört iş parçacığı (`-t 4`), beam size 5 (`-bs 5`), hızlandırma/çıktı seçenekleri ve SRT üretimidir.

## Oluşturulan Çıktılar

Her başarılı işlemde kaynak dosyanın bulunduğu klasörün altında, tarih ve saat bilgisi eklenmiş yeni bir sonuç klasörü oluşturulur.

Örnek klasör adı:

~~~text
Kayit_desifre_20261220_143015/
├── desifre.txt
├── altyazi.srt
├── zaman_kodlu.txt
└── desifre.json
~~~

Aynı isimde bir klasör zaten varsa mevcut klasörün üzerine yazılmaz; benzersiz bir klasör adı oluşturmak için sonuna sıra numarası eklenir.

### Dosyaların içeriği

| Dosya | Açıklama |
|---|---|
| `desifre.txt` | Zaman kodu olmadan, konuşma segmentlerinin birleştirilmiş metni |
| `altyazi.srt` | Whisper tarafından oluşturulan SRT altyazı çıktısı |
| `zaman_kodlu.txt` | Her metin segmentini başlangıç ve bitiş zamanıyla gösteren okunabilir TXT |
| `desifre.json` | Kaynak dosya adı, model, kullanılan donanım modu, dil, tam metin ve segment verileri |

TXT ve SRT dosyaları UTF-8 BOM destekli kodlamayla kaydedilir. JSON dosyası UTF-8 olarak, Türkçe karakterler korunarak yazılır.

JSON yapısının temel alanları:

~~~json
{
  "video": "ornek_kayit.mp4",
  "model": "Large V3 — en yüksek kalite",
  "donanim": "Vulkan",
  "language": "tr",
  "text": "Birleştirilmiş deşifre metni",
  "segments": [
    {
      "start": 0.0,
      "end": 3.5,
      "text": "Örnek konuşma segmenti."
    }
  ]
}
~~~

Yukarıdaki değerler yapıyı göstermek için örnektir. Gerçek alan değerleri seçilen dosyaya ve işlem sonucuna göre oluşturulur.

## Otomatik İndirme ve Yerel Önbellek

Uygulama, motor ve model dosyalarını her çalıştırmada yeniden indirmez. Dosyalar kullanıcı profilinin yerel uygulama verisi alanında saklanır.

Varsayılan ana veri dizini:

~~~text
%LOCALAPPDATA%\EbubekirBastama-AI
~~~

Önemli alt dizinler:

~~~text
EbubekirBastama-AI/
├── python-env/
├── models/
│   ├── ggml-large-v3.bin
│   ├── ggml-large-v3-q5_0.bin
│   └── ggml-large-v3-turbo-q5_0.bin
└── vulkan-v1.4.0/
    ├── whisper-cli.exe
    └── gerekli DLL dosyaları
~~~

Bu ağaç, uygulamanın kullandığı önbellek konumlarını gösterir; tüm model dosyalarının aynı anda indirilmiş olmasını gerektirmez. Yalnızca seçilen model ihtiyaç duyulduğunda indirilir.

Önceki sürümden `CUMHA-AMD` önbellek dizini mevcutsa ve yeni veri dizini henüz oluşturulmamışsa uygulama eski dizini kullanmayı sürdürebilir.

### Motor güvenliği ve doğrulama

Vulkan motoru, üçüncü taraf `eviscerations/whisper-windows-mcp` projesinin v1.4.0 Windows Vulkan yayınından alınır. Uygulama MCP hizmetini başlatmaz; arşivden yalnızca `whisper-cli.exe` ve gerekli DLL dosyalarını kullanır.

İndirme ve ayıklama sırasında:
- Arşiv boyutu için 1 GiB üst sınırı uygulanır.
- Arşiv SHA-256 değeri kontrol edilir.
- Mutlak yollar, üst dizine çıkış içeren yollar, sürücü belirten yollar ve sembolik bağlantılar reddedilir.
- Yinelenen arşiv girdileri reddedilir.
- Yalnızca gerekli CLI ve aynı dizindeki DLL dosyaları ayıklanır.
- Gerekli CLI/DLL seti doğrulanmadan motor hazır kabul edilmez.
- Var olan motor klasörü otomatik olarak silinmez veya üzerine yazılmaz.

Model dosyaları da indirme tamamlandıktan sonra SHA-256 ile doğrulanır. Doğrulama başarısız olursa dosya geçerli model olarak kullanılmaz.

## Arayüz ve Kontroller

| Kontrol | Görevi |
|---|---|
| Dosya seç | Desteklenen ses/video dosyasını seçer |
| Sürükle-bırak alanı | Destek etkinse dosya bırakılarak seçim yapılmasını sağlar |
| Yapay zekâ modeli | Kullanılacak Whisper modelini belirler |
| Donanım | AMD Vulkan otomatik CPU yedek veya yalnız CPU modunu seçer |
| Yeniden başlat | Seçili kaynak ve ayarlarla deşifreyi tekrar başlatır |
| Durdur | Devam eden işlemi iptal eder ve çalışan alt süreci sonlandırır |
| Metni kopyala | Sonuç metnini panoya kopyalar |
| Çıktı klasörü | Sonuçların kaydedildiği dizini açar |
| İlerleme çubuğu | İşlem/indirme ilerlemesini gösterir |
| Deşifre metni | Whisper tarafından üretilen metni gösterir |

Arayüz, Tkinter/ttk üzerine kuruludur. Koyu renk paleti, özel çizilmiş etkileşimli düğmeler, durum göstergeleri, ilerleme çubuğu ve kaydırılabilir metin alanı içerir. Özel düğmeler fareyle kullanımın yanı sıra Enter ve Space tuşlarıyla da tetiklenebilir.

## Hata Yönetimi ve İptal

Uygulama; dosya seçimi, indirme, motor doğrulama, model doğrulama, FFmpeg ve Whisper CLI aşamalarında oluşan hataları yakalayarak arayüz üzerinden bildirir.

- Desteklenmeyen uzantılar dosya seçimi sırasında reddedilir.
- Motor veya model indirmeleri sırasında iptal bayrağı kontrol edilir.
- İndirilen dosyalar doğrulanmadan kullanılmaz.
- Whisper alt sürecinin çıkış kodu kontrol edilir.
- GPU denemesi hata verirse otomatik mod CPU yolunu dener.
- Kullanıcı **Durdur** düğmesine bastığında çalışan alt süreç sonlandırılır.
- Pencere kapatılırken işlem devam ediyorsa kullanıcıya işlemi durdurup durdurmayacağı sorulur.

## Bilinen Sınırlamalar

- Deşifre dili kaynak kodunda Türkçe (`tr`) olarak sabitlenmiştir; arayüzde dil seçimi bulunmaz.
- Dosya seçim filtresi kaynak kodunda listelenen uzantılarla sınırlıdır.
- Video işleme sırasında ilk ses akışı (`0:a:0`) kullanılır; çoklu ses akışları arasında seçim arayüzü yoktur.
- Ses, Whisper'a verilmeden önce mono 16 kHz PCM WAV biçimine dönüştürülür.
- GPU hızlandırması Vulkan sürücüsüne, ekran kartına ve motor uyumluluğuna bağlıdır.
- GPU modunun seçilmesi tek başına GPU'nun gerçekten kullanıldığını garanti etmez; uygulama motor çıktısında Vulkan/Radeon kullanımına dair işaret arar.
- GPU başarısız olduğunda CPU yedeği devreye girebilir ve işlem belirgin şekilde uzayabilir.
- Model dosyaları büyük olabilir; ilk indirme internet hızına ve seçilen modele bağlı olarak zaman alır.
- Deşifre kalitesi ses kaydının temizliği, konuşmacıların üst üste konuşması, arka plan gürültüsü, mikrofon kalitesi ve model seçimine bağlıdır.
- Otomatik bağımlılık kurulumu internet erişimi gerektirir.
- Kaynak kodunda birim test paketi veya otomatik test çalıştırma altyapısı tanımlanmamıştır.

## Güvenlik ve Gizlilik

Deşifre çıkarımı yerel Whisper CLI ve yerel model dosyasıyla gerçekleştirilir. Ses dosyası, deşifre için bir bulut transkripsiyon API'sine gönderilmez. Bununla birlikte ilk kurulumda motor ve model dosyalarının indirilmesi için internet bağlantısı kullanılır.

Dikkat edilmesi gerekenler:
- Hassas kayıtları yalnızca işleme yetkiniz bulunan durumlarda kullanın.
- Sonuç dosyaları kaynak dosyanın bulunduğu klasöre yazılır; bu klasörün erişim izinlerini kontrol edin.
- İndirilen üçüncü taraf motor ve Python paketleri için kullanılan kaynakları ve sürümleri göz önünde bulundurun.
- SHA-256 kontrolü dosya bütünlüğü kontrolüdür; tek başına tüm tedarik zinciri risklerini ortadan kaldırmaz.
- Deşifre metnini yayımlamadan veya paylaşmadan önce isim, tarih, sayı ve özel bilgileri kontrol edin.
- Otomatik konuşma tanıma hatalı kelime, eksik cümle veya yanlış zamanlama üretebilir; çıktı insan kontrolünden geçirilmelidir.

## Sorun Giderme

### Python sürümü desteklenmiyor
Python 3.10 veya üzeri 64-bit bir sürüm kurun. Komut satırında `python --version` ile kontrol edin.

### Tkinter başlatılamıyor
Python kurulumunuzda Tcl/Tk bileşenlerinin bulunduğunu doğrulayın. `tkinterdnd2` paketi Tkinter'ın yerini tutmaz.

### Otomatik paket kurulumu başarısız
İnternet bağlantınızı kontrol edin. Python paket deposuna erişimin ve kullanıcı profilindeki uygulama veri dizinine yazma izninin bulunduğundan emin olun.

### FFmpeg bulunamadı
Uygulama önce sistem PATH'inde `ffmpeg` arar; bulamazsa `imageio-ffmpeg` paketinin sağladığı FFmpeg yürütülebilir dosyasını kullanır. Otomatik kurulum tamamlanmadıysa:

~~~bash
python -m pip install imageio-ffmpeg
~~~

### Vulkan motoru indirilemiyor veya doğrulanamıyor
İnternet erişimini ve GitHub yayın adresine bağlantıyı kontrol edin. SHA-256 uyuşmazlığında uygulama motoru çalıştırmaz. Motor klasörü eksik/hasarlıysa uygulama mevcut klasörü silmediği için klasörü kendiniz yedekleyip yeniden adlandırdıktan sonra tekrar deneyebilirsiniz.

### Model indirilemiyor veya doğrulanamıyor
Hugging Face erişimini kontrol edin. İndirme yarıda kesilirse tekrar deneyin. SHA-256 kontrolü başarısız olan model dosyası kullanılmaz.

### GPU çalışmıyor
Güncel ve Vulkan destekli AMD grafik sürücüsü kullandığınızı kontrol edin. Sorun devam ederse **Yalnız CPU** modunu seçin. CPU modu daha yavaş çalışabilir.

### Deşifre metni boş veya işlem başarısız
Kaynak dosyada ses kanalı bulunduğunu, dosyanın oynatılabildiğini ve desteklenen bir biçimde olduğunu kontrol edin. Gürültülü veya çok düşük seviyeli kayıtlar sonucu olumsuz etkileyebilir.

## Proje Dosyası

Bu depo uygulamanın ana Python kaynak dosyasını içerir:

~~~text
ebubekir-bastama-ai-desifre/
└── Ebubekir_Bastama_AI_Desifre.py
~~~

Arayüz logosu kaynak dosyanın içinde WebP verisi olarak gömülüdür. FFmpeg, Vulkan motoru ve GGML model dosyaları kaynak depoya gömülmez; ihtiyaç duyulduğunda yerel önbelleğe indirilir.

## Kullanılan Açık Kaynak Bileşenler

- **whisper.cpp:** Yerel Whisper konuşma tanıma yürütme altyapısı ve GGML modelleri.
- **eviscerations/whisper-windows-mcp v1.4.0:** Windows Vulkan CLI/DLL dağıtımı. Uygulama yalnızca gerekli komut satırı programını ve DLL dosyalarını kullanır.
- **FFmpeg:** Ses/video kaynağından mono 16 kHz PCM WAV üretmek için.
- **tkinterdnd2:** Tkinter arayüzünde dosya sürükle-bırak desteği.
- **imageio-ffmpeg:** Sistem FFmpeg'i bulunmadığında FFmpeg yürütülebilir dosyası sağlamak için.
- **Pillow:** Uygulama içinde gömülü WebP logoyu görüntülemek için.

Üçüncü taraf projelerin kendi lisansları ve kullanım koşulları geçerlidir. Bu depoda ayrıca bir `LICENSE` dosyası bulunmuyorsa projenin lisansı hakkında varsayım yapılmamalıdır.

## Katkı ve Geri Bildirim

Hata bildirimi, iyileştirme önerisi ve teknik geri bildirimler GitHub deposunun Issues alanı üzerinden iletilebilir. Bildirimlerde mümkünse Python sürümünü, Windows sürümünü, seçilen modeli, donanım modunu ve hata mesajını paylaşın. Hassas ses kayıtlarını veya kişisel verileri herkese açık issue içeriklerine eklemeyin.

## Geliştirici

**Ebubekir Bastama**

- GitHub: [@ebubekirbastama](https://github.com/ebubekirbastama)
- Proje deposu: [ebubekir-bastama-ai-desifre](https://github.com/ebubekirbastama/ebubekir-bastama-ai-desifre)

---

<p align="center">
  <strong>Ebubekir Bastama AI Deşifre</strong><br>
  <sub>Yerel yapay zekâ ile ses ve video kayıtlarını metne dönüştürün.</sub>
</p>
