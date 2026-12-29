# kurulum

SonicX Python 3 ile yazıldı, Windows 10/11 ve Linux üzerinde çalışıyor. Araçların hepsi `Program/` altında, ortak kod `Program/Config/` içinde. Ana giriş noktası `SonicX.py`, kurulum için hazırlanan dosya `Setup.py`.

## gerekenler

- Python 3 ve pip
- git (clone ile kuracaksanız)
- Linux'ta dosya ve klasör seçme pencereleri için tkinter: `sudo apt install python3-tk`
- rar arşivlerinde şifre denemesi için sistemde `unrar` ya da `unar` kurulu olmalı, `rarfile` bu aracı çağırıyor

## clone edip kurma

```bash
git clone https://github.com/exploitbey/SonicX.git
cd SonicX
python Setup.py
```

`Setup.py` sırayla şunları yapıyor:

1. Ekranı temizler (`cls` ya da `clear`).
2. `python -m pip install --upgrade pip` ile pip'i günceller.
3. `python -m pip install -r requirements.txt` ile bağımlılıkları kurar.
4. `Config.py` içindeki Telegram ve guns.lol adreslerini tarayıcıda açar.
5. `python SonicX.py` ile ana menüyü başlatır.

Linux'ta aynı adımlar `pip3` ve `python3` ile çalışır.

`Setup.py` kullanmadan da kurabilirsiniz:

```bash
pip install -r requirements.txt
python SonicX.py
```

## bağımlılıklar

`requirements.txt` içindeki paketler ve hangi araçlarda kullanıldıkları:

| paket | nerede kullanılıyor |
| --- | --- |
| colorama | `Config/Util.py`, terminal renkleri |
| requests | HTTP isteği atan neredeyse bütün araçlar |
| beautifulsoup4 | Username Tracker, Email Tracker, Phishing Attack, Website Info Scanner, Website URL Scanner |
| dnspython | Email Lookup (MX, SPF, DMARC sorguları) |
| bcrypt | Hash Encryptor, Hash Decryptor |
| instaloader | Instagram OSINT |
| phonenumbers | Phone Number Lookup, D0x Create |
| exifread, piexif, pillow | Get Image Exif |
| pyzipper, rarfile | Zip Password Crack |
| urllib3 | Website Info Scanner (`InsecureRequestWarning` kapatmak için) |

## klasör düzeni

```text
SonicX.py                      ana menü
Setup.py                       kurulum ve başlatma
requirements.txt
Program/                       23 araç + Info.py + Site.py
Program/Config/Config.py       araç adı, sürüm, bağlantılar
Program/Config/Util.py         renkler, bannerlar, ortak fonksiyonlar
1-Output/DoxCreate/            D0x Create çıktıları (D0x - <isim>.txt)
1-Output/PhishingAttack/       Phishing Attack ile kaydedilen HTML kopyaları
2-Input/Headers/UserAgent.txt  rastgele User-Agent listesi (1001 satır)
2-Input/WorldList/             şifre listeleri
```

`1-Output` altındaki iki klasörde sadece birer açıklama dosyası duruyor, üretilen çıktılar `.gitignore` ile dışarıda bırakılıyor.

### wordlist klasörü

Hash Decryptor ve Zip Password Crack, `2-Input/WorldList` klasöründeki dosyaları sırayla açıp her satırı dener. Repoda bu klasörde dört zip arşivi var (PasswordList ve Rockyou, ikişer parça). Script'ler dosyaları düz metin olarak okuduğu için arşivleri açıp içindeki `.txt` dosyalarını aynı klasöre çıkarmak gerekiyor. İstediğiniz listeyi de bu klasöre atabilirsiniz.

### user agent listesi

`Util.ChoiceUserAgent()` `2-Input/Headers/UserAgent.txt` içinden rastgele bir satır seçer. Dosya boşsa sabit bir Chrome User-Agent değeri döner. Username Tracker, Email Tracker, Phishing Attack ve üç website aracı seçilen User-Agent'ı ekrana yazar.

## kurulumu kontrol etme

```bash
python -m compileall -q Program SonicX.py Setup.py
python SonicX.py
```

Menü açılıyorsa kurulum tamam demektir.

## sık görülen hatalar

- `Modules of the python library required for SonicX are not installed...` yazısı geliyorsa `colorama` kurulu değil, `pip install -r requirements.txt` çalıştırın.
- Bir araç açılırken `Error Module: No module named ...` basıyorsa o aracın paketi eksik, requirements kurulumunu tekrar edin.
- Linux'ta `No module named 'tkinter'` alıyorsanız `python3-tk` paketini kurun. Get Image Exif, Zip Password Crack ve Database Search bu paket olmadan açılmaz.
- `rarfile` hataları genelde sistemde `unrar` olmamasından kaynaklanır.
- İlk açılışta bannerın üstünde `Update Available: ...` yazısı çıkabilir. Bu satır GitHub'daki `Program/Config/Config.py` içindeki `version_tool` değeriyle yerel sürümü karşılaştırır, kurulumu etkilemez.
