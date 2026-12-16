# 🔴 ULTRON — Komut Rehberi (Kopya Kağıdı)

> Tüm komutlar hem masaüstünden hem Telegram'dan çalışır.
> Riskli olanlar (mesaj gönderme, uygulama kapatma) onay kartı ister.

> ⚙️ **Ayarlar:** sol menü → *Çekirdek Ayarları*. Üstteki kutuya aradığını yaz (Ctrl+F):
> "mikrofon", "şifre", "telegram", "port"… ya da soldan bölüm seç. Değiştirdiklerin alt
> çubukta sayılır; **Kaydet** (Ctrl+S) ya da **Geri al**.

---

## 📱 WHATSAPP

### Kişi ekleme / yönetme
```
whatsapp kişi ekle: annem = 0555 111 22 33
whatsapp kişi ekle: patron = +905551112233
whatsapp kişileri listele
whatsapp kişi sil: annem
```
> Numara biçimleri hepsi kabul: `0555 111 22 33` · `05551112233` · `+905551112233`

### Mesaj gönderme (nasıl yazarsan yaz anlar)
```
anneme whatsapp at yarın gelemeyeceğim        ← fiil ortada, iki nokta yok
anneme whatsapp'tan yaz akşam geliyorum
whatsapp ile anneme geç kalacağım de
whatsapp'tan anneme naber kanka gönder
anneme whatsapptan geliyorum yaz
annem'e whatsapp'tan mesaj gönder: iyi akşamlar
anneme iyi akşamlar yazılı mesaj gönder whatsapp üzerinden
anneme mesaj at: yoldayım                     ← "whatsapp" demeden de olur
```
> **Kesme işareti gerekmez:** "anneme" de "annem'e" kadar geçerli.
> **"whatsapp" demeden** yazarsan kanalı REHBERDEN bulur: alıcı WhatsApp
> rehberindeyse WhatsApp'tan, e-posta rehberindeyse mailden gider.
> İkisinde de yoksa **tahmin yürütmez** — önce `whatsapp kişi ekle:` ile ekle.
> "anneme" yazsan da rehberdeki "annem"i bulur (ek toleransı).
> Rehberde olmayan kişiye ham numarayla da gönderebilirsin:
> `05321234567'ye whatsapp'tan mesaj gönder: selam`

---

## 📱 TELEGRAM HIZLI ERIŞIM BUTONLARI VE SLASH KOMUTLAR

Telegram sohbetinizin altında açılan **Hızlı Buton Takımı** veya Telegram klavyesindeki `/` işaretine basarak kullanabileceğiniz hazır komutlar:

### Hızlı Butonlar & Slash Komutlar
```text
📸 Ekran Görüntüsü    /ekran        ← PC ekranının anlık görüntüsünü fotoğraf olarak atar
↵ Enter               /enter        ← PC'de Enter tuşuna basar
⌨️ Alt+Enter          /alt_enter    ← PC'de Alt+Enter kombinasyonu basar
📋 Ctrl+C             /ctrl_c       ← Kopyalama (Ctrl+C) tuşuna basar
📋 Ctrl+V             /ctrl_v       ← Yapıştırma (Ctrl+V) tuşuna basar
❌ Alt+F4             /alt_f4       ← Aktif pencereyi kapatır (Alt+F4)
☀️ Sabah Brifingi     /brifing      ← Günlük hava, döviz ve hatırlatma brifingi verir
📊 Sistem Durumu                     ← CPU, RAM, Disk kullanımını raporlar
🎙️ Canlı Konuş       /canli        ← Telefonda Ultron'la SESLİ KONUŞMA sayfasını açar (bkz. 🎙️ SES)
⭐ Özel Kısayollarım  /ozel         ← Kendi eklediğin dinamik kısayol butonları menüsü
🎛️ Menüyü Kapat                      ← Hızlı buton takımını gizler (tekrar açmak için /menu)
```

### ⭐ Canlı Özel Kısayol Ekleme & Silme
```text
kısayol ekle: Photoshop = ctrl+alt+shift+p    ← Menüye yeni özel buton ve tuş ekler
kısayol ekle: VS Code = code                  ← Uygulama çalıştırma kısayolu ekler
kısayol ekle: Terminal = ctrl+alt+t           ← Özel tuş kombinasyonu ekler
kısayol sil: Photoshop                        ← Eklenen özel kısayolu siler
```

---

## 📧 E-POSTA (Gmail)

### Kişi ekleme / yönetme
```
mail kişi ekle: annem = ornek@gmail.com
mail kişileri listele
mail kişi sil: annem
```

### Mail gönderme
```
anneme mail at yarın gelemeyeceğim                   ← iki nokta gerekmez
patronuma mail gönder toplantı ertelendi
hocama mail at konu: staj raporu                     ← "konu:" başlık olur
kendime mail gönder: Toplantı | yarın 14:00'te       ← "|" öncesi KONU, sonrası İÇERİK
annem'e mail gönder: naber nasılsın                  ← konu otomatik olur
x@y.com'a eposta yolla merhaba                       ← rehbersiz, doğrudan adrese
```
> Kesme işareti gerekmez ("anneme" = "annem'e"). `konu:` yazdığın yer başlık
> olur, alıcı sanılmaz.

---

## ⏰ HATIRLATMA
```
yarın 14:00 toplantıyı hatırlat
cuma akşam 8'de maç var hatırlat          ← akşam 8 = 20:00 anlar
pazartesi 10:00 rapor için alarm kur      ← hafta günleri çalışır
saat 23 de ilaç içmeyi hatırlat
10 dakika sonra çay demle hatırlat
yarın sabah ilaç içmeyi hatırlat          ← sabah=08:00 öğlen=12:00 akşam=19:00 gece=22:00
öbür gün doktora gitmeyi hatırlat         ← 2 gün sonrası
hatırlatmalarımı göster
```
> Saat söylemezsen günün bölümünden varsayılan saat kurulur. Açık saat
> verirsen o kazanır: "akşam 8'de" → 20:00.

## 🤖 ZAMANLANMIŞ GÖREVLER (her gün otomatik)
```
zamanla: 08:30 sabah brifingi
her gün 21:00 dolar kaç
zamanlanmış görevler                      ← listele
zamanlama sil: 3
```
> Varsayılanlar: 08:00 sabah brifingi · 22:00 akşam raporu (Telegram'a da gider)

## 🧠 HAFIZA
```
hatırla: araba plakam = 34 ABC 123        ← açık kayıt
en sevdiğim dizi Dark                     ← otomatik öğrenir
benim adım Mehmet / 25 yaşındayım / mesleğim yazılımcı
ankara'da yaşıyorum                       ← hava durumu şehrini de günceller!
```

## 🧠 ÖĞRENME (geçmiş sohbetlerden)
```
ne öğrendin                               ← alışkanlıkların ve öğrenilmiş kalıpların raporu
neler öğrendin
hakkımda ne biliyorsun
şunu unut: biraz kısar mısın              ← yanlış öğrenilmiş bir ifadeyi siler
öğrendiklerini unut                       ← tüm öğrenilmiş kalıpları siler (arşiv kalır)
```
> **Nasıl öğreniyor?**
> • **Hatırlama:** Eski konuşmalar arşivleniyor; bir şey sorduğunda o konuyla ilgili
>   geçmiş konuşmaların cevabıma dahil oluyor. ("kedimin adı neydi" → hatırlar)
> • **Alışkanlık:** Hangi komutu ne sıklıkla, hangi saatte kullandığın sayılıyor.
> • **Düzeltme:** Bir cümlemi anlamazsam ve sen aynı şeyi başka türlü söyleyip
>   başarırsan, o ifadeyi öğrenirim. İkinci kez olunca kalıcı olur ve kullandığımda
>   sana `_(🧠 öğrenilmiş kalıp: …)_` diye bildiririm — yanlışsa `şunu unut:` de.
> • **Ruh hâli:** Sohbet mesajlarının tonu turun yanına yazılıyor; raporda
>   "keyifsiz mesajların çoğu gece saatlerinde" gibi bir satır çıkabiliyor.
> ⚠️ Şifre/PIN/token geçen mesajlar arşive **hiç girmez**.

### 💡 Öneriler (alışkanlıktan otomasyon)
```
önerilerin neler                          ← gözlediğim alışkanlıklardan öneri listesi
bekleyen öneri var mı
1. öneriyi uygula                         ← öneriyi kurar (görev / kısayol)
öneriyi kabul et                          ← tek öneri varsa numara gerekmez
1. öneriyi reddet                         ← bir daha sormam
öneriyi boşver
```
> Aynı şeyi 5+ kez yaptığında sana **sorarım**: "her gün 08:00'de hava durumu
> çalıştırayım mı?" veya "bu komut için kısayol oluşturayım mı?".
> • **Hiçbir şey kendiliğinden kurulmaz** — sen "uygula" demeden olmaz.
> • **Reddettiğin bir daha sorulmaz.**
> • Zaten kurulu bir görev/kısayol için öneri gelmez.
> • Kurduğun şey geri alınabilir: `zamanlanmış görevler` → `zamanlama sil: 3`,
>   kısayol için `kısayol sil: <ad>`.
> • Mesaj gönderen komutlar (WhatsApp/mail/dosya gönderme) **asla** öneriye dönüşmez.
> Öneriler `ne öğrendin` raporunun sonunda da görünür.

### 🙋 Ultron kendisi sorar (izinli inisiyatif)
Ultron bazen kendiliğinden bir iş **teklif eder** ve cevabını bekler:
- 2 saattir ara vermeden çalışıyorsan → "10 dakikalık mola sayacı kurayım mı?"
- Takvimde 25–60 dk sonra bir etkinlik varsa → "10 dakika önce hatırlatayım mı?"
- Gece 00:30'dan sonra hâlâ bilgisayar başındaysan → "yatma vakti hatırlatayım mı?"
- Alışkanlık önerileri (yukarıdaki) de bu yoldan sorulabilir.
- Sohbette "su içmeyi unutuyorum" dersen → "1 saat sonrasına hatırlatma kurayım mı?"
  (altında _Evet dersen kurulacak: …_ yazar)
```
evet / olur / tamam / kur                 ← teklifi yapar
hayır / gerek yok / istemiyorum           ← bir daha sormaz
şimdi değil / sonra                       ← bugünlük geçer, ret sayılmaz
```
> • **Evet demeden hiçbir şey yapılmaz.** Başka bir şey yazarsan teklif düşer.
> • Günde en çok 8 teklif, iki teklif arası en az 30 dk; 23:00–08:00 telefona gelmez.
> • Bilgisayarın başındaysan masaüstünde kart, değilsen Telegram'da düğmeler.
> • Kapatmak için: Ayarlar → 🤖 Davranış → **Kendiliğinden öneri getirsin**.

## 📂 DOSYA
```
indirilenler'deki son pdf'i aç
masaüstündeki safi_cv pdf'i aç            ← isimle arama
masaüstündeki resimleri listele
belgelerdeki son word dosyasını bul
oku: C:\yol\dosya.pdf                     ← içeriğini okur/özetler
```
> Klasörler: indirilenler, masaüstü, belgeler, resimler, videolar, müzikler
> Türler: pdf, resim, video, müzik, excel, word, sunum, zip, metin, kurulum

## 📝 NOTLAR
```
not al: yarın market listesi lazım
not: kablo almayı unutma
şunu not et bugün hava çok güzeldi
aklımda kalsın: kapıcıya para verilecek
notlarımı göster                          ← son 15 not
notlarımı sil                             ← hepsini temizler
```

## 🧮 HESAP MAKİNESİ
```
125 * 48 kaç eder
17 + 33
yüz yirmi beş çarpı kırk sekiz            ← sözel sayılar da çalışır
340 bölü 4
```
> LLM'e sorulmaz — güvenli matematik motoru hesaplar (yanlış cevap ihtimali yok).

## 🕐 SAAT / TARİH
```
saat kaç
bugün ayın kaçı
bugün günlerden ne
bugünün tarihi ne
```
> Gerçek sistem saatinden okunur, modele sorulmaz.

## ⏱️ SAYAÇ
```
10 dakika sayaç kur
25 dakikaya kur
yarım saat sonra uyar
zamanlayıcı 5 dakika
```
> Sayaç hatırlatma olarak kaydedilir — süre dolunca bildirim + Telegram.

## ⏯️ ÇALAN MÜZİĞİ KONTROL
```
şarkıyı geç / sonraki şarkı
önceki şarkı / başa sar
müziği duraklat / devam ettir
müziği durdur
```
> Sohbet penceresinin altındaki ⏮ ⏯ ⏭ butonları da aynı işi yapar (mesaj yazmadan).

## 🔎 DOSYA BUL & GÖNDER (telefondan da çalışır)
```
staj raporunu bul                         ← alt klasörler dahil TÜM PC'de arar
bilgisayarımda cv ara
son pdf dosyalarını listele
sunum dosyası nerede
```
> Sonuçlar numaralı gelir. Sonra:
```
1'i bana gönder                           ← dosya Telegram'a düşer 📤
2'yi anneme mail at                       ← e-posta EKİ olarak gider (onay ister)
3'ü patrona whatsapp'tan gönder           ← WhatsApp'a ekler (onay ister)
```
> **Çok sonuç varsa:** kaç dosya bulunduğunu söyler, ilk 10'unu gösterir.
```
devamını göster                           ← sonraki 10 (numaralar 11'den devam eder)
diğerlerini göster · gerisini göster · daha fazla
```
> Numaralar genel sıradır: 2. sayfada `12'yi bana gönder` diyebilirsin.
> **Ya da daralt:** "hangisi?" diye sorduğunda adından bir parça yaz —
```
rapor dosyalarını bul        → 26 dosya bulundu, hangisi?
haftalık                     → aramayı daralttım: rapor + haftalık (18 dosya)
staj                         → rapor + haftalık + staj (3 dosya)
```
> Alakasız bir şey yazarsan (`teşekkürler`) arama sanmaz, normal sohbete döner.
> Tek adımda da olur: `staj raporunu anneme mail at`
> — tek eşleşme varsa direkt gönderir, birden fazlaysa "hangisi?" diye sorar.

### Dosyayı açma
```
staj raporu dosyasını aç                  ← varsayılan uygulamayla açar
son pdf'i aç
1'i aç                                    ← listeden seçerek
```
> ⚠️ `.exe` `.bat` `.ps1` `.msi` gibi dosyaları "açmak" onları **çalıştırmaktır** —
> bunlarda onay kartı çıkar. Belge/resim/PDF sorusuz açılır.
> Not: `chrome aç` hâlâ uygulama başlatır, dosya aramaz.

### Takma adlar (kim kimdir)
```
patronum Ahmet Kaya demek                 ← öğretir
annem Ayşe Ceylan'dır
hocam aslında Mehmet Yılmaz
patronum = Ahmet Kaya
```
> Sonra `patronuma whatsapp'tan yaz: selam` diyebilirsin.
> **Onay kartında kimin kastedildiği yazar:** `patronuma → Ahmet Kaya`
> Ultron sohbetten takma ad ÖĞRENMEZ, sadece yukarıdaki gibi açıkça söylersen.
> Benzer isimler (`patron`, `patronlar`) çözülmez — yanlış kişiye gitmesin diye.

### Bağlamdan devam etme
```
staj raporunu bul
onu aç                                    ← "onu" = az önce bulunan dosya
onu anneme gönder
```
> Neyi kastettiğini varsaydığını yazar: _(bağlamdan: 'onu' → staj raporu.pdf)_
> 15 dakika sonra bağlam düşer, tekrar sorar. Telefondaki konuşma masaüstüne karışmaz.

### İndeks yönetimi
```
dosya indeksi durumu                      ← kaç dosya, son tarama ne zaman
dosya indeksini güncelle                  ← yeniden tarar (~15 sn)
```
> İndeks açılışta kurulur, sonra 6 saatte bir kendini yeniler.
> **Güvenlik:** `.env`, `*.pem`, `*.kdbx`, `id_rsa`, `config.json` gibi sır taşıyan
> dosyalar indekse HİÇ girmez — telefondan bulunamaz, gönderilemez.
> Başkasına gönderim her zaman onay kartı ister; "bana gönder" istemez.

## 📋 PANO
```
panoyu oku
panoyu özetle
panoyu çevir                              ← varsayılan İngilizce
panoyu almancaya çevir                    ← 8 dil destekli
panoyu açıkla
panoya yaz: merhaba dünya
```

## 👁️ EKRAN OKUMA VE SEÇME (OCR)

**Ana akış — ekranı anla, numarayla seç:**
```
ekranda ne var                            ← numaralı öğe listesi verir
  →  1. Tarkan - Kuzu Kuzu (Official Video)
     2. Sezen Aksu - Şarkı Söylemek Lazım
     3. Barış Manço - Gülpembe
     Hangisini açayım?
3'ü aç · 2'yi aç · ikinciyi aç · sonuncuyu aç · kuzu kuzu olanı aç
```
> Kelime çöplüğü değil **seçilebilir öğe listesi** döner. Liste 5 dakika
> hatırlanır; ekran değişirse bayatlar ve yeniden okuman istenir.
> Masaüstünden okuyup **Telegram'dan seçebilirsin** — ekran tektir.

**Diğer:**
```
ekranda ne yazıyor · ekranı oku           ← aynı akış
ekrandaki hatayı açıkla                   ← hatayı okur + çözüm önerir
ekranı özetle · ekrandaki metni çevir
ekranda kaydet var mı                     ← bulursa tıklama koordinatını verir
tüm ekranı oku                            ← tek pencere değil, her şey
```
> Telegram'da `/ekran` menüsünden butonlarla da yapabilirsin.
> **Hangi pencere okunur?** Ultron'un kendi penceresi değil — **arkasındaki**
> ilk gerçek pencere. "Ekranda ne yazıyor" derken sohbet kutunu kastetmiyorsun.
>
> **Gizlilik:** Okunan metin **sadece yerel modele** (Ollama/Kobold) gider.
> Sağlayıcı Gemini ise ekran içeriği **gönderilmez**, Ultron bunu söyler.
>
> Windows'un yerleşik OCR'ı kullanılır: model indirmesi yok, internet yok,
> ~0.2 saniye. Kurulu tek dil Türkçe — İngilizce arayüzlerde hata payı artar.

## 🖱️ EKRANDAKİ DÜĞMEYE TIKLAMA
```
ekranda Kaydet'e tıkla
ekranda Tamam butonuna bas
ekranda "İzin Ver"e tıkla                 ← boşluklu adlar için tırnak
Gönder butonuna tıkla
```
> **Önce fareSİZ dener.** Düğmeyi erişilebilirlik ağacında bulursa (Level 2)
> fare hiç oynamaz. Bulamazsa (Electron, oyun, uzak masaüstü) ekranda OCR ile
> görüp koordinatına tıklar (Level 3). Göremezse **hiçbir şey yapmaz** —
> "bir yere kör tıklama" diye bir seçenek yok.
>
> **Tıklamayı iptal eden dört durum:** ① yazı ekranda birden çok yerde geçiyor
> (hangisi olduğu belirsiz) ② hedef pencere ön planda değil ③ pencere okuma ile
> tıklama arasında taşındı ④ o noktanın sahibi başka bir pencere (araya bildirim
> girmiş). Dördünde de sana tıklamadığını söyler.
>
> `enter bas`, `ctrl+s bas` bu komut DEĞİLDİR — onlar ⌨️ tuş komutlarıdır.

## 🎯 ODAK MODU (Pomodoro)
```
25 dakika odaklan                         ← ses %20'ye iner
45 dk pomodoro başlat
odak durumu                               ← kaç dakika kaldı
odaklanmayı iptal et
```

## 🖥️ SİSTEM
```
whatsapp aç / spotify aç / vs code aç     ← Store uygulamaları dahil hepsi
chrome kapat                              ← onay ister
sesi %40 yap / sesi kıs / sessize al
tuğkan dan geber şarkısını çal            ← YouTube Music'te başlatır
ekran görüntüsü al                        ← Masaüstüne PNG
ekran görüntüsü al ve telegrama gönder    ← cebine fotoğraf
bilgisayarı kilitle
sistem durumu nedir                       ← CPU/RAM/disk/pil raporu
```

## 🌍 CANLI BİLGİ
```
hava durumu nasıl                         ← bugün + yarın + ertesi gün
dolar kaç / euro kaç
atatürk kimdir                            ← Wikipedia
teknoloji haberleri                       ← Google News
sabah brifingi                            ← hava + döviz + hatırlatmalar
akşam raporu                              ← gün özeti + yarının işleri
haftalık analiz raporu
```

## 🎙️ SES
```
(mikrofon butonu veya) Hey Ultron...      ← sesli uyanma
sus                                       ← konuşmayı anında keser
```
> **"Hey Ultron" iki kelime birlikte söylenmeli.** Tek başına "Ultron" artık
> uyandırmaz — yalnız "ultra" duyunca uyanmak, "dolar kaç lira" gibi sıradan
> cümlelerde de tetikliyordu.
>
> **Mikrofon:** Ayarlar → 🎙️ Ses ve Mikrofon → listeden seç → **Test et** ve 3 saniye
> konuş; seviye çubuğu sesinle dolmalı. "Stereo Karışımı" listede yok — o bir
> mikrofon değil, hoparlörden çıkan sesi kaydeder.
>
> **İnternet yoksa** sesli komut yine çalışır (çevrimdışı tanıma), ama daha az
> isabetlidir; ULTRON ne duyduğunu "📴 çevrimdışı tanındı: …" diye yazar.

### 📞 Telefonda canlı konuşma (Canlı Konuş)
Telegram'da **🎙️ Canlı Konuş** düğmesine bas (ya da `/canli` yaz) → gelen düğmeye dokun →
açılan sayfada **Konuşmaya başla** → mikrofona izin ver. **Dinleme senin elinde:** küreye
dokun → konuş → susunca (~1 sn) ya da küreye tekrar dokununca cümle gider → Ultron sesiyle
cevap verir ve **"Konuşmak için dokun"** diye bekler (bu sırada hiçbir şey dinlenmez).
Ultron konuşurken küreye dokunursan susar ve seni dinler. Sesli konuşmada cevaplar kısadır
(1-2 cümle). Sesli komutlar da çalışır; riskli olanlar "evet" demeni bekler.
Eller serbest istersen **"Sürekli dinle"** kutusunu işaretle: her cevaptan sonra kendiliğinden
dinler, araya sesle de girebilirsin. Bitirmek için **Bitir**'e bas ya da "tamam / kapat /
sohbeti bitir" de; 3 dakika konuşmazsan mikrofon kapanır. Sesli konuşamadığın yerde alttaki
"Ya da yaz…" kutusu var.
```
/canli                                    ← bağlantı düğmesini gönderir
```
> **Bir kerelik kurulum (Tailscale — telefon her yerden, yalnız SENİN cihazların):**
> 1. Bilgisayara ve telefona Tailscale kur, ikisinde de aynı hesapla giriş yap.
> 2. Tailscale yönetim paneli → DNS → **MagicDNS** ve **HTTPS Certificates**'ı aç.
> 3. Bilgisayarda bir kez: `tailscale serve --bg 8898` — "Serve is not enabled" deyip bir
>    bağlantı verirse onu aç, **Enable**'a bas; komut kendiliğinden tamamlanır.
>
> **Bağlantı Ultron her açıldığında değişir** — eski bağlantı çalışmaz, kimseyle paylaşma.
> Kapatmak istersen: Ayarlar → 📱 Telegram → **Canlı Konuş** (açık bağlantı da kapanır).

## 🎛️ MODLAR
```
çalışma modu / oyun modu / dinlenme modu
```
> Kendi modunu Mod & Rutin Yöneticisi'nden kurabilirsin (çok adımlı).

## 📱 TELEGRAM ÖZEL
- 🎙️ **Sesli mesaj** at → yazıya çevirip komut olarak işler; cevabı yazılı **ve sesli not**
  olarak döner (Ayarlar → 📱 Telegram → "Sesli mesaja sesli cevap" ile kapatılabilir; yazılı komuta sesli not gitmez)
- 📎 **Dosya/fotoğraf** gönder → PC'nin İndirilenler'ine kaydeder
- `/start` → yardım menüsü

## ⌨️ UZAKTAN KLAVYE / TUŞ KOMBİNASYONU (Telegram & Masaüstü)
```
tuş: ctrl+enter               ← Ekrana Ctrl+Enter tuş kombinasyonu basar
tuş: enter                    ← Klavyeden Enter basar
tuş: alt+f4                   ← Aktif pencereyi kapatır (Alt+F4)
1 2 3 4 enter                 ← Ekrana 1 2 3 4 yazıp Enter'a basar
1234 enter'a bas              ← Ekrana 1234 yazıp Enter'a basar
yaz: merhaba dunya enter      ← Metni yazıp Enter basar
enter bas · f5 e bas · escape'e bas · yukarı ok bas
ctrl c yap · alt tab          ← artı işareti yazmak zorunda değilsin
```

### Günlük dille kısayollar (`ctrl+` yazmadan)
```
kopyala           → Ctrl+C          yapıştır          → Ctrl+V
kes               → Ctrl+X          geri al           → Ctrl+Z
ileri al          → Ctrl+Y          hepsini seç       → Ctrl+A
kaydet            → Ctrl+S          yazdır            → Ctrl+P
yenile            → F5              tam ekran         → F11
yeni sekme        → Ctrl+T          sekmeyi kapat     → Ctrl+W
kapanan sekmeyi aç→ Ctrl+Shift+T    görev yöneticisi  → Ctrl+Shift+Esc
alt tab           → Alt+Tab         masaüstüne dön    → Win+D
diğer pencereye geç→ Alt+Tab        pencereyi kapat   → Alt+F4
pencereyi küçült  → Win+↓           pencereyi büyüt   → Win+↑
sayfa başına git  → Ctrl+Home       sayfa sonuna git  → Ctrl+End
sayfa aşağı/yukarı→ PgDn / PgUp     yakınlaştır       → Ctrl++
```
> `sesi kes` bir ses komutudur (Ctrl+X değil), `masaüstünü göster` dosya
> listeleme komutudur — ikisi de bilerek bu tablonun dışında.
> `Zen'e geç` bir PENCERE komutudur (Alt+Tab değil) — aşağıdaki bölüme bak.
> Telegram'dan ekran görüntüsü alıp ekrandaki onay penceresini gördüğünde bu komutlarla uzaktan doğrudan yanıt verebilirsin.

---

## 📱 ARKA PLAN UYGULAMALARI
```
arka planda ne çalışıyor       ← numaralı liste (RAM'iyle birlikte)
çalışan uygulamalar neler
3'ü kapat  ·  3 kapat          ← listedeki numaraya göre kapatır
Notepad kapat                  ← isme göre kapatır
Docker kapat                   ← Docker'ın tüm arka plan süreçlerini birlikte sonlandırır
```
> Her kapatmadan sonra **güncel liste tekrar gösterilir** — numaralar kaydığı için
> "2'yi de kapat" derken ekrandaki yeni listeye bak.
> "hayır" / "gerek yok" dersen kapatma sorusu kapanır.
> ⚠️ Kapatma yalnızca AÇIK kapatma komutuyla olur: "chrome aç" uygulamayı açar,
> "saat 3'te hatırlat" hiçbir şey kapatmaz.

---

## 🪟 AÇIK PENCERELER
```
açık pencereleri göster        ← numaralı liste
hangi pencereler açık
Zen penceresine geç  ·  Zen'e geç
Chrome'a geç  ·  VS Code'a geç  ·  Telegram'a geç
Notepad penceresini öne getir
```
> Pencere simge durumundaysa büyütülür ve en öne getirilir.

---

## 🎵 MÜZİK: ÇALMA, ÇALANI OKUMA, SÖZLER
```
Barış Manço Gülpembe çal       ← varsayılan tarayıcıda YouTube Music açar
Gülpembe oynat
müzik aç
spotify'da Barış Manço çal     ← açıkça Spotify denince Spotify'da arar
şu an ne çalıyor               ← WinRT medya oturumundan okur (Spotify/YouTube/VLC)
çalan şarkı ne
şarkı sözlerini bul: Gülpembe  ← lrclib'den çeker
sözleri bul                    ← çalan şarkının sözleri
```

---

## 👁️ AKILLI EKRAN TAKİPÇİSİ
```
ekranda Claude açılınca haber ver
ekranda İndirme Bitti çıkınca uyar
ekranda X kaybolunca haber ver
ekran takip durumu
ekran takibini durdur
```
> Hedef bulununca sesli + Telegram bildirimi gider.
> Ultron'un KENDİ penceresi taranmaz ve alarm **değişimde** verilir: komutu yazdığın
> anda ekranda duran kelime takibi tetiklemez.

---

## 🎙️ CANLI ÇİFT YÖNLÜ SESLİ SOHBET
```
canlı sesli sohbeti başlat     ← (veya avatarın altındaki 🎙️ butonu)
sesli sohbeti kapat            ← ya da tek başına: dur · yeter · tamam · iptal
```
> Açıkken Ultron her yanıtından sonra dinlemeye geri döner (sesli okuma kapalı olsa da).
>
> **Kapatma yalnız tek başına söylenen sözlerle olur.** "Müziği durdur",
> "ekran takibini durdur", "hatırlatmayı iptal et" normal komuttur, sohbeti
> kapatmaz — eskiden kapatıyordu.
>
> **Kendiliğinden kapanma:** üst üste 2 kez ses gelmezse, üst üste 2 dinleme
> hatası olursa ya da sohbet 10 dakikayı geçerse kapanır ve sebebini yazar.
> Tek bir sessizlik ya da tek bir hata kapatmaz, tekrar dinler.
>
> ⚠️ Ultron konuşurken mikrofon kapalıdır (kendi sesini duymasın diye), yani
> sözünü sesle kesemezsin. Susturmak için **"sus"** yaz ya da 🎙️ butonuna bas.

---

## 👾 MASAÜSTÜ AVATARI (hızlı eylem barı)
Kenar çubuğundaki **👾 MASAÜSTÜ AVATARI** düğmesi ya da tepsi menüsünden açılır.
Avatarın altındaki kavisli bar:

| Buton | Ne yapar |
|-------|----------|
| 💬 | Hızlı komut balonunu açar/kapatır |
| 🎙️ | Canlı sesli sohbeti başlatır/kapatır |
| ⏯️ | Müziği oynatır/duraklatır |
| ⏭️ | Sonraki şarkı |
| 👁️ | 3D imleç takip gözünü açar/kapatır |
| 🎯 | Odak modunu (Pomodoro) başlatır |

> Avatara tek tık → komut balonu · çift tık → ana pencere · sağ tık → tema/medya menüsü.
> Avatara dosya sürükleyip bırakabilirsin (görsel → ekran okuma, diğer → oku ve özetle).

---

## 💰 FİNANS VE BÜTÇE TAKİBİ
```
KAYIT
bugün markete 350 TL harcadım          ← kaydeder (kategori: market)
benzine 1200 lira verdim                ← kaydeder (kategori: ulasim)
yemeğe 200 TL ödedim                    ← kaydeder (kategori: yemek)
kiraya 12.500 TL ödedim                 ← binlik ayraçlı tutar doğru okunur → 12.500,00 TL
arabaya 1.250,75 TL harcadım            ← kuruş da doğru okunur → 1.250,75 TL

ÖZET (dönem belirtebilirsin)
bugün ne kadar harcadım                 ← sadece bugün
bu hafta harcamalarım                   ← son 7 gün
bu ayki harcamalarım nerede             ← içinde bulunulan ay
bu yıl ne harcadım                      ← içinde bulunulan yıl
tüm zamanların harcaması                ← baştan beri
harcama özeti göster                    ← dönem demezsen VARSAYILAN: bu ay

Telegram: /harcama  ·  💰 Harcama Özeti butonu
```
> **Not:** Türkçe yazımda binlik ayracı NOKTA, ondalık VİRGÜLDÜR — "1.200 TL" bin iki yüz
> liradır, 1,20 lira değil. Ultron bunu doğru okur (`tests/test_finance_tracker.py` kilitler).
> Para kuruş cinsinden (tam sayı) saklanır, kuruş kayması olmaz.

---

## 🌐 YEREL HTTP WEBHOOK API (Mobil & Akıllı Ev)

> **VARSAYILAN KAPALI.** Ayarlar → 🔗 Yerel API → *Yerel HTTP API*'yi aç, *Üret* ile
> token oluştur ve kaydet. Token olmadan sunucu başlamaz.

```
GET  http://127.0.0.1:8899/api/status
POST http://127.0.0.1:8899/api/command    gövde: {"command": "hava durumu"}
```

Her istekte ŞU İKİSİ ZORUNLU:
```
X-Ultron-Token: <Ayarlar'dan aldığın token>
Content-Type: application/json          (yalnız POST)
```

Örnek (curl):
```
curl -X POST http://127.0.0.1:8899/api/command ^
     -H "X-Ultron-Token: TOKENIN" ^
     -H "Content-Type: application/json" ^
     -d "{\"command\": \"hava durumu\"}"
```

Cevap:
```
{"success": true, "intent": "WEATHER", "response": "...", "onay_bekliyor": false}
```
> `onay_bekliyor: true` ise komut RİSKLİ bulunmuştur ve **çalıştırılmamıştır** —
> onayı Ultron penceresinden ya da Telegram'dan vermen gerekir.

**Güvenlik:** yalnız `127.0.0.1` dinlenir (dışarıdan erişilemez). Tarayıcıdan
gelen istekler (`Origin`/`Referer` taşıyanlar) doğru token'la bile reddedilir —
zararlı bir web sayfasının arka planda Ultron'a komut göndermesini engeller.

---

## 🤖 AJAN MODU (anlaşılmayan ve çok adımlı istekler)

Ayarlar → 🤖 Davranış → **Ajan modu**: `Kapalı` (varsayılan) · `Yerel (Ollama)` · `Hibrit (Claude, yoksa Ollama)`.
Hızlı komutlar ("chrome aç", "sesi %50 yap") her modda eskisi gibi anında çalışır.
Ajan yalnızca Ultron'un kalıplarla ANLAMADIĞI ya da çok adımlı cümleleri üstlenir:

- "bugün dışarı çıksam üşür müyüm" → hava aracı çağrılır, cevap ondan kurulur
- "önce dolar kaç bak, sonra yarın 10'da bankayı aramayı hatırlat"
- Cevabın altında hangi araçların çalıştığı yazar: `(🤖 yerel · qwen3:4b-instruct: hava_durumu✓)`

**Güvenlik:** mesaj/dosya gönderme ve ekrana tıklama gibi işlerde ajan durur ve
onay kartı açar — "evet" demeden hiçbir şey gönderilmez. Hibrit modda ekran, pano
ve dosya İÇERİĞİ okuyan araçlar Claude'a verilmez.

## 🎙️ SESLİ KOMUTTA "ORTAM KONUŞMASI"

Mikrofon 15 kelimeden uzun ve "Ultron" diye başlamayan bir cümle duyarsa (TV,
yan odadaki konuşma) onu **komut olarak işlemez** ve sohbete not düşer. Uzun bir
komutun varsa **"Ultron, ..."** diye başla. Canlı sesli sohbetteyken uzun cümleler
sohbet cevabı alır ama yine de hiçbir eylem çalıştırmaz.

## 📱 TELEGRAM'DA YAZIYLA ONAY

Onay kartı geldiğinde butona basmak yerine yazabilirsin:
- `evet` / `onayla` — ya da `evet` + aynı komut ("evet bilgisayarı kapat")
- `hayır` / `iptal` / `vazgeç` — iptal
- Başka bir şey yazarsan bekleyen onay iptal olur ve yeni mesajın komut olarak işlenir.

## 🎙️ BİLGİSAYARDA SESLE ONAY

Komutu sesle verdiysen ve onay kartı açıldıysa Ultron soruyu sesli sorar
("Emin olmak istiyorum: chrome kapat. Yapayım mı? Evet ya da hayır de.") ve
mikrofonu cevabın için bir kez açar. Canlı sesli sohbette zaten dinlemeye devam eder.
- `evet` / `tamam` / `olur` / `evet yap` / `aynen` — onay
- `hayır` / `iptal` / `vazgeç` / `yapma` / `gerek yok` / `yanlış` — iptal (yeni komut sayılmaz)
- Onay beklerken söylenen `tamam` ve `iptal` karta gider, canlı sohbeti kapatmaz.
  Sohbeti kapatmak için `dur` de.

## 🔁 KISA TAKİP CÜMLELERİ (sesle ve yazıyla)

```
ne dedin / tekrar söyler misin / duyamadım   ← son cevabımı tekrar söylerim
biraz daha kıs / daha da kıs / daha yüksek   ← son komut ses ise sesi bir adım daha değiştiririm
sesi biraz daha aç                           ← her zaman ses komutu
bir daha / tekrarla / aynısını yap           ← son komutu yinelerim
```
> "Bir daha" yalnız ses, medya, müzik, ekran görüntüsü, hava, döviz, saat,
> hesap, tuş ve brifing komutlarını yineler. Mesaj, mail, dosya gönderme ya da
> uygulama açıp kapatma güvenlik için yinelenmez; açıkça söylemen gerekir.
> Hangi komutu yinelediğim cevabın başında yazar.

---
*Bu dosya: `KOMUTLAR.md` — proje kökünde durur, yeni özellik eklendikçe güncellenir.*

