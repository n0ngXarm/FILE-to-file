# FILE-to-file

<p align="center"><img src="assets/logo.png" width="140" alt="FILE-to-file logo"></p>

<p align="center">
  <b>เครื่องมือแปลงไฟล์ความเร็วสูงและอเนกประสงค์สำหรับ Linux (GNOME Nautilus) และ Windows</b><br>
  <i>Ultra-fast, local, offline file converter suite for Linux GNOME Nautilus and Windows.</i>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/License-MIT-blue.svg" alt="License: MIT">
  <img src="https://img.shields.io/badge/Python-3.9+-yellow.svg" alt="Python: 3.9+">
  <img src="https://img.shields.io/badge/Platform-Linux%20%7C%20Windows-orange.svg" alt="Platform: Linux and Windows">
  <a href="https://github.com/n0ngXarm/FILE-to-file/actions/workflows/tests.yml"><img src="https://github.com/n0ngXarm/FILE-to-file/actions/workflows/tests.yml/badge.svg" alt="Tests"></a>
  <a href="https://ko-fi.com/n0ngXarm"><img src="https://img.shields.io/badge/Ko--fi-F16061?style=flat&logo=ko-fi&logoColor=white" alt="Ko-fi"></a>
  <a href="https://buymeacoffee.com/n0ngXarm"><img src="https://img.shields.io/badge/Buy_Me_A_Coffee-FFDD00?style=flat&logo=buy-me-a-coffee&logoColor=black" alt="Buy Me A Coffee"></a>
</p>

<p align="center">
  <a href="https://github.com/n0ngXarm/FILE-to-file/releases/download/v1.2.0/FILE-to-file-1.2.0-windows-x64-setup.exe"><img src="https://img.shields.io/badge/Download-Windows%201.2.0%20Setup.exe-107973?style=for-the-badge" alt="Download Windows Setup.exe"></a>
  <a href="https://github.com/n0ngXarm/FILE-to-file/releases/latest"><img src="https://img.shields.io/badge/Releases-Latest%20v1.2.0-205b97?style=for-the-badge" alt="Latest Release"></a>
</p>

<p align="center"><b>ใช้ฟรี 100% ออฟไลน์</b> · Windows มี Setup.exe พร้อม runtime + เมนู Send To · Linux ติดตั้งผ่าน <code>./install.sh</code></p>

---

[ภาษาไทย](#ภาษาไทย) | [English](#english)

---

<a name="ภาษาไทย"></a>
## ภาษาไทย

**FILE-to-file** ออกแบบมาเพื่อให้ผู้ใช้งาน Linux สามารถแปลงไฟล์หลายประเภทได้ง่ายเพียงแค่ **"คลิกขวาแล้วสั่งแปลงไฟล์ได้ทันที"** ในโปรแกรมจัดการไฟล์ (Nautilus) โดยทำงานแบบ **Offline 100%** บนเครื่องของคุณ ไม่มีการอัปโหลดไฟล์ส่วนตัวขึ้น Cloud ปลอดภัย รวดเร็ว และรองรับชื่อไฟล์ภาษาไทย

### ฟังก์ชันเด่น

เมนูออโต้ตรวจความพร้อมของตัวแปลงและไฟล์ที่เลือกก่อนแสดงเป้าหมาย รูปแบบที่ยังไม่พร้อมจะถูกซ่อนพร้อมแจ้งชื่อไว้ เช่น PDF→Word/EPUB เมื่อยังไม่มี backend, แยกเสียงจากวิดีโอไม่มีเสียง, ICO จากภาพเล็กกว่า 16×16, รวม GIF จากภาพขนาดต่างกัน และ APNG จาก GIF ภาพเดียว

รูปภาพตรวจการเข้ารหัสตัวอย่างขนาดเล็กตามชนิดสี/ขนาดจริง ส่วนเสียงและวิดีโอตรวจแทร็ก decoder, encoder, container และ filters ที่มีใน runtime ปัจจุบัน สมุดงานหลายชีตจะเสนอ CSV เมื่อเปิดหน้าต่างเลือกชีตได้เท่านั้น หากไม่มีเป้าหมายที่พร้อมใช้ ระบบจะแจ้งเหตุผลแทนการเลือกฟอร์แมตให้เอง ภาพเคลื่อนไหวที่ส่งออกเป็นภาพนิ่งระบุว่าเก็บเฉพาะภาพแรก

* **Smart Auto Convert (วิเคราะห์อัจฉริยะ)**: ตรวจจับเนื้อหาไฟล์จริง (MIME Type) แม้ไฟล์จะไม่มีนามสกุล พร้อมเปิดหน้าต่างแนะนำฟอร์แมตที่เหมาะสมให้เลือก
* **ไม่เขียนทับไฟล์เดิม**: หากมีไฟล์ชื่อซ้ำ ระบบจะเติม `_1`, `_2` ต่อท้ายอัตโนมัติ
* **หน้าต่าง UI ทันสมัย**: ใช้ดีไซน์ **GNOME Libadwaita / GTK4** สวยงาม ขนาดใหญ่ ชัดเจน รองรับทั้ง Dark Mode และ Light Mode
* **แจ้งเตือนผ่านระบบ**: มี Desktop Notification แจ้งเตือนเมื่อกำลังแปลงและเมื่อเสร็จสิ้น

---

### การใช้งานใน 1 คลิกผ่านเมนูคลิกขวา (Clean & Zero Clutter)

```text
เลือกไฟล์ -> คลิกขวา -> Scripts -> FILE-to-file
```

เมื่อกดใช้งาน ระบบจะเปิดหน้าต่าง **Smart Auto UI (Libadwaita)** ขึ้นมาทันที พร้อมตรวจจับประเภทไฟล์และมีตัวเลือกแปลงครอบคลุมทั้ง 4 หมวด:
1. **Video & Audio**: แปลงวิดีโอ (MP4, MKV, AVI, MOV), ดูดเสียงเป็น MP3, แปลงเสียง Lossless WAV, OGG, MOV to MP4
2. **Image**: แปลง PNG, JPG, WebP, ICO, JFIF to PNG, ภาพถ่าย iPhone (HEIC to JPG/PNG), เวกเตอร์ SVG $\leftrightarrow$ PNG
3. **PDF & Documents**: แปลง PDF เป็น Word (.docx) แก้ไขได้, PDF เป็นรูปภาพ, รวมรูปภาพหลายไฟล์เป็น PDF, แปลง Word/Office/Text เป็น PDF, E-book EPUB
4. **GIF**: แปลงคลิปวิดีโอเป็นภาพเคลื่อนไหว GIF คมชัดสูง, แปลง GIF กลับเป็นวิดีโอ MP4, รวมภาพนิ่งเป็น GIF, APNG

### ฟอร์แมตที่เพิ่ม

| หมวด | เป้าหมายที่เลือกได้เพิ่ม |
| --- | --- |
| รูปภาพ | TIFF, BMP, TGA, JPEG2000 (`.jp2`) |
| เสียง | FLAC, OPUS, M4A, AAC |
| วิดีโอ | MKV, MOV, AVI |
| เอกสารข้อความ | DOCX ↔ ODT / RTF / TXT UTF-8 |
| ตาราง | XLSX ↔ CSV / ODS และ CSV ↔ ODS |

เลือกไฟล์แล้วใช้เมนู FILE-to-file เดิมได้ทันที ระบบแสดงเฉพาะเป้าหมายที่เข้ากับชนิดเอกสาร เช่น ไม่เสนอ Word ให้กับไฟล์ Excel

- **CSV**: ถ้าสมุดงานมีหลายชีต จะให้เลือกชีตก่อนส่งออก บันทึกค่าในชีตที่เลือกเป็น UTF-8 พร้อม BOM ไม่เก็บสูตรหรือรูปแบบตาราง ชื่อไฟล์มี `_sheet_2` เป็นต้น
- **CSV → XLSX/ODS**: นำเข้าเป็นข้อความ เพื่อรักษารหัส เลขศูนย์นำหน้า และข้อความที่มีเครื่องหมาย `=` ไว้ตรงตาม CSV
- **TXT**: เก็บเฉพาะข้อความ รูปแบบหน้า ตาราง และภาพประกอบจะไม่อยู่ในไฟล์ TXT
- **JPEG2000**: ต้องใช้ Pillow ที่มีตัวเข้ารหัส OpenJPEG; ตรวจแล้วมีใน runtime ที่ใช้ทดสอบครั้งนี้
- ฟอร์แมตใหม่ใช้เครื่องมือเดิม ไม่ต้องติดตั้งแพ็กเกจเพิ่ม ไฟล์ต้นฉบับและผลลัพธ์เดิมไม่ถูกเขียนทับ

ตัวอย่าง CLI (รันจากโฟลเดอร์โปรเจกต์):

```bash
python3 -m core.image_converter to_tiff /path/to/image.png
python3 -m core.video_audio to_flac /path/to/audio.wav
python3 -m core.video_audio to_mkv /path/to/video.mp4
python3 -m core.pdf_doc office_to_odt /path/to/document.docx
python3 -m core.pdf_doc office_to_csv --sheet 2 /path/to/workbook.xlsx
```

---

### วิธีติดตั้ง (Quick Install)

เปิด Terminal แล้วคัดลอกคำสั่งด้านล่างไปวางเพื่อติดตั้งได้ทันที:

```bash
git clone https://github.com/n0ngXarm/FILE-to-file.git
cd FILE-to-file
./install.sh
```

ตัวติดตั้งตรวจ Python/Pillow ก่อนติดตั้งเมนู และรายงานตัวแปลงเสริมที่ยังขาด โดยไม่ติดตั้งแพ็กเกจ Python ให้อัตโนมัติ

ความพร้อมของแต่ละฟอร์แมตขึ้นกับเครื่องมือที่ติดตั้งใน Python/ระบบเดียวกับที่เมนูเรียก:

| งาน | เครื่องมือที่ต้องมี |
| --- | --- |
| รูปภาพทั่วไป | Pillow |
| SVG เป็นภาพ | ImageMagick หรือ cairosvg |
| HEIC | pillow-heif หรือ decoder ระบบที่รองรับ HEIC |
| PDF เป็น PNG/JPG | PyMuPDF หรือ Poppler (`pdftoppm`), ค่าเริ่มต้น 300 DPI |
| PDF เป็น Word | pdf2docx |
| Office/Text เป็น PDF | LibreOffice |
| PDF เป็น EPUB | Calibre (`ebook-convert`) |
| EPUB เป็น PDF | Calibre หรือ pandoc พร้อมเครื่องมือสร้าง PDF |
| วิดีโอ/เสียง/GIF/APNG | FFmpeg |

เมื่อเลือก GIF/APNG จะมีตัวเลือกแปลงภาพเคลื่อนไหวที่เกี่ยวข้อง การแปลงภาพถ่ายเป็น SVG จะฝังภาพ PNG โดยรักษาสีและขนาด ไม่ได้เปลี่ยนรายละเอียดภาพเป็นเส้นเวกเตอร์ ส่วน Potrace ใช้เฉพาะภาพขาวดำแบบ 1-bit เมื่อมีติดตั้ง

#### คำสั่งติดตั้ง Dependencies ของแต่ละ Distro:
* **Fedora / RHEL:** `sudo dnf install -y ffmpeg poppler-utils libreoffice zenity libnotify`
* **Ubuntu / Debian / Mint:** `sudo apt update && sudo apt install -y ffmpeg poppler-utils libreoffice zenity libnotify-bin`
* **Arch Linux:** `sudo pacman -S --needed ffmpeg poppler libreoffice-fresh zenity libnotify`

---

### วิธีใช้งาน
1. เปิด **Files (Nautilus)**
2. คลิกขวาที่ไฟล์ที่ต้องการ (เลือกไฟล์เดียวหรือหลายไฟล์พร้อมกันก็ได้)
3. เลือก **Scripts** $\rightarrow$ **FILE-to-file**
4. หน้าต่าง **Smart Auto UI** จะเปิดขึ้นมาพร้อมตรวจจับประเภทไฟล์และแสดงตัวเลือก ให้เลือกฟอร์แมตแล้วกด **"เริ่มแปลงไฟล์"**
5. ไฟล์ผลลัพธ์จะถูกสร้างขึ้นในโฟลเดอร์เดียวกันทันที

---

<a name="english"></a>
## English

**FILE-to-file** is an open-source, offline file converter tool tailored for Linux GNOME Nautilus desktop environment. Convert videos, audio, images, PDFs, and documents natively from your right-click context menu.

### Key Features

Smart Auto offers only targets supported by the installed backends and selected input. It checks image encoders, media streams/codecs/muxers/filters, and sheet-picker availability. Unavailable targets are hidden; first-frame exports are labelled. Missing PDF-to-Word/EPUB backends do not appear as selectable options.
* **Smart Auto Convert**: Deep MIME inspection detects the actual file type and pops up a modern Libadwaita dialog offering the most sensible target formats.
* **Collision-Safe**: Never overwrites existing files; auto-appends `_1`, `_2` cleanly.
* **100% Offline & Private**: All conversions execute locally on your machine with no third-party cloud uploads.
* **Modern GNOME UI**: Powered by Libadwaita/GTK4 with adaptive dark/light mode and comfortable typography.

### Installation
```bash
git clone https://github.com/n0ngXarm/FILE-to-file.git
cd FILE-to-file
./install.sh
```

Additional targets include TIFF/BMP/TGA/JP2, FLAC/OPUS/M4A/AAC, MKV/MOV/AVI, Writer formats DOCX/ODT/RTF/TXT and spreadsheets XLSX/ODS/CSV. CSV export selects one sheet and writes UTF-8 with BOM; CSV imports preserve literal text and leading zeroes.

The installer checks Python/Pillow and reports missing optional backends; it does not install Python packages automatically. PDF-to-Word requires pdf2docx, PDF-to-EPUB requires Calibre, and HEIC requires a compatible decoder. PDF image output defaults to 300 DPI. Raster-to-SVG preserves the image in an embedded PNG; it does not turn colour photographs into vector paths.

---

## ชุดโปรแกรมออฟไลน์ฟรีจาก n0ngXarm (Desktop Suite)

| โปรแกรม | ความสามารถหลัก | แพลตฟอร์ม |
| --- | --- | --- |
| **[FILE-to-file](https://github.com/n0ngXarm/FILE-to-file)** | แปลงไฟล์รูปภาพ, PDF, เอกสาร Office, วิดีโอ, เสียง และ GIF ออฟไลน์ 100% | Linux · Windows |
| **[GETEdit](https://github.com/n0ngXarm/GETEdit)** | จัดหน้า PDF, แก้ไข/พิมพ์ข้อความทับ และรวมเอกสารหลายรูปแบบ | Linux · Windows |
| **[Allzip](https://github.com/n0ngXarm/Allzip)** | บีบอัดไฟล์และโฟลเดอร์เป็น ZIP เต็มสปีดทุกคอร์ใน 1 คลิก | Linux · Windows |
| **[Send-to-device](https://github.com/n0ngXarm/Send-to-device)** | ส่งไฟล์และโฟลเดอร์ระหว่างอุปกรณ์ของคุณผ่าน Tailscale Taildrop | Linux · Windows · macOS |

---

## การสนับสนุน / Support & Donation
โปรเจกต์นี้เปิดให้ทุกคนใช้งานได้ **ฟรี 100% (Free & Open Source)** ภายใต้สัญญาอนุญาต MIT  
หากเครื่องมือนี้ช่วยให้คุณประหยัดเวลาและทำงานสะดวกขึ้น สามารถร่วมสนับสนุนผู้พัฒนาได้ครับ:

<details>
<summary><b>สแกนผ่าน PromptPay QR (คลิกเพื่อดู QR Code)</b></summary>
<br>
<p><i>สแกนผ่านแอปธนาคารไทยได้ทุกธนาคาร (เงินเข้าบัญชีผู้พัฒนาโดยตรง 0% ค่าธรรมเนียม):</i></p>
<p align="left">
  <img src="assets/promptpay.jpeg" alt="PromptPay QR Code" width="220">
</p>
</details>

<br>

<details>
<summary><b>ช่องทางสนับสนุนสากล (Ko-fi / Buy Me a Coffee)</b></summary>
<br>
<p align="left">
  <a href="https://ko-fi.com/n0ngXarm">
    <img src="https://ko-fi.com/img/githubbutton_sm.svg" alt="ko-fi" height="34">
  </a>
  &nbsp;&nbsp;
  <a href="https://buymeacoffee.com/n0ngXarm">
    <img src="https://img.buymeacoffee.com/button-api/?text=Buy me a coffee&slug=n0ngXarm&button_colour=FFDD00&font_colour=000000&font_family=Cookie&outline_colour=000000&coffee_colour=ffffff" height="34" alt="Buy Me A Coffee" />
  </a>
</p>
<ul>
  <li><b>Ko-fi:</b> <a href="https://ko-fi.com/n0ngXarm">ko-fi.com/n0ngXarm</a></li>
  <li><b>Buy Me a Coffee:</b> <a href="https://buymeacoffee.com/n0ngXarm">buymeacoffee.com/n0ngXarm</a></li>
  <li><b>GitHub Sponsor:</b> กดปุ่ม <b>Sponsor</b> ที่ด้านบนของ Repository ได้เลยครับ</li>
</ul>
</details>

---

## License
This project is licensed under the [MIT License](LICENSE).

## Windows 10/11 x64

[ดาวน์โหลด FILE-to-file 1.2.0 Setup.exe](https://github.com/n0ngXarm/FILE-to-file/releases/download/v1.2.0/FILE-to-file-1.2.0-windows-x64-setup.exe) · [ผลและไฟล์ตรวจสอบ (SHA-256)](https://github.com/n0ngXarm/FILE-to-file/releases/tag/v1.2.0)

FILE-to-file มีหน้าต่าง Desktop GUI (`app.py`) และตัวติดตั้ง Inno Setup แบบ per-user (`FILE-to-file-1.2.0-windows-x64-setup.exe`) สร้างและทดสอบผ่าน Windows CI พร้อมทางลัด Start Menu และ **Send To** (คลิกขวาไฟล์ → Send to → FILE-to-file) โดยไม่ต้องติดตั้ง Python เพิ่ม

ชุดติดตั้งรวม Python, Tk และ Pillow ไว้แล้ว (แปลงรูปภาพและรวมภาพเป็น PDF ได้ทันที) และตรวจจับเครื่องมือเสริมบน `PATH` อัตโนมัติ (FFmpeg สำหรับวิดีโอ/เสียง/GIF, LibreOffice สำหรับ Office, Poppler สำหรับ PDF เป็นรูปภาพ) อ่านรายละเอียดและข้อจำกัดใน [docs/WINDOWS_INSTALLER.md](docs/WINDOWS_INSTALLER.md)

ไฟล์ยัง **ไม่มีลายเซ็นดิจิทัล** จึงอาจมี SmartScreen เตือน มี checksum และรายงานการสแกน Microsoft Defender ในหน้า release โปรแกรมไม่เพิ่ม firewall exceptions, antivirus exclusions, services หรือ startup tasks การทดสอบ CI ไม่ใช่การยืนยันบนเครื่อง Windows 10/11 ของผู้ใช้จริง

## Agent instructions

Read [AGENTS.md](AGENTS.md), PROJECT_PROGRESS.md and the project skill under `.agents/skills/` before maintenance. These are repository-local instructions; no global installation is needed.
