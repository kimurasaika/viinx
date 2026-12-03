# VIINX Fan Hub (เว็บแฟนเมด)

เว็บรวมข้อมูลวง **VIINX (ヴィンス · วิ้งซ์)** จาก A Lot Of Tone: สมาชิก รูป เพลงและเนื้อเพลง ตารางงาน อัปเดตจาก X และหน้าค้นหา
เว็บนี้เป็น **แฟนเมด ไม่ใช่ช่องทางทางการของวง**

- เว็บจริง: https://viinx-fan.vercel.app
- Stack: [Astro 7](https://docs.astro.build) (static site) แล้ว deploy บน Vercel

## สิ่งที่ต้องมีก่อนเริ่ม (Requirements)

| เครื่องมือ | เวอร์ชัน | ใช้ทำอะไร |
|---|---|---|
| Node.js | **>= 22.23** (ดู `engines` ใน `package.json`) | build / dev server |
| npm | มากับ Node | ติดตั้ง dependencies |
| Python | 3.10 ขึ้นไป (ไม่ต้องลง package เพิ่ม) | สร้างไฟล์ข้อมูล `src/data/*.json` ใหม่ (`scripts/build_data.py`) |
| Git | อะไรก็ได้ | |
| Vercel CLI (ไม่บังคับ) | `npm i -g vercel` | deploy จากเครื่องตัวเอง |
| บัญชี Vercel (ไม่บังคับ) | ต้องได้สิทธิ์ในโปรเจกต์ `viinx` | deploy production |

ระหว่าง build ต้องต่ออินเทอร์เน็ต เพราะระบบดึงตารางงานจาก Idol Track ถ้าดึงไม่ได้จะใช้ข้อมูลจาก `src/data/idoltrack-cache.json` แทน build จึงยังผ่าน

## เริ่มต้นใช้งาน

```sh
git clone https://github.com/kimurasaika/viinx.git
cd viinx
npm install
npm run dev        # http://localhost:4321
npm run build      # ได้ไฟล์ static ใน dist/
npm run preview    # เปิดดูผล build
```

## โครงสร้างโปรเจกต์

```text
src/pages/        หน้าเว็บ: index, schedule, members/[slug], songs/[slug], x, search
src/lib/          data.js (รวมข้อมูล), idoltrack.js (ดึงตารางงานตอน build)
src/data/         members.json, songs.json (สร้างจากสคริปต์), idoltrack-cache.json
scripts/          build_data.py: สร้าง members.json / songs.json
_research/        ข้อมูลดิบ: x_posts_raw.json (โพสต์รูปจาก X), desc_*.txt (คำอธิบาย MV ที่มีเนื้อเพลง)
.github/workflows daily-rebuild.yml: สั่ง rebuild วันละ 2 ครั้ง
```

## ข้อมูลมาจากไหน

- **รูปสมาชิก**: มาจากโพสต์ของบัญชีทางการ [@VIINX_Thailand](https://x.com/VIINX_Thailand) ตั้งแต่ 2026-07-05 (วันเปิดตัวสมาชิกรุ่นปัจจุบัน)
  - **เว็บไม่ได้เก็บไฟล์รูปไว้เอง** หน้าเว็บโหลดรูปตรงจาก `pbs.twimg.com` และทุกรูปลิงก์กลับไปที่โพสต์ต้นทาง ถ้าวงลบโพสต์ รูปนั้นจะหายจากเว็บด้วย
  - ใน `_research/x_posts_raw.json` เก็บแค่ ID ในรูปแบบ `{status_id: [date, "<Tag>", [media_id, ...]]}` โดย `<Tag>` มาจากแฮชแท็ก `#<Tag>VIINX` ระบบจะเก็บไว้เป็นรูปของสมาชิกคนนั้นเฉพาะโพสต์ที่มีแท็กสมาชิกคนเดียว
- **เนื้อเพลง / เครดิต**: มาจากคำอธิบายใต้ MV ทางการบน YouTube ([@VIINX.Thailand](https://www.youtube.com/@VIINX.Thailand))
- **ตารางงาน**: มาจาก [Idol Track](https://idoltrack.thaicyberpoint.com) ผ่าน MCP endpoint สาธารณะ (artist id กลุ่ม `1096` สมาชิก `1244`–`1251`)

- **จับคู่รูปกับงาน (คาดคะเน)**: `scripts/fetch_events.py` ดึงงานที่ VIINX ขึ้นมาจาก Idol Track เก็บไว้ที่ `_research/viinx_events.json` จากนั้น `build_data.py` จับคู่ด้วยหลักนี้: วงลงรูปในวันธรรมดาหลังงานสุดสัปดาห์ รูปจึงถูกจับคู่กับงานรอบล่าสุดที่จบก่อนวันลงรูป ปุ่ม fancam จะเปิดหน้าค้นหาใน YouTube ไม่ใช่คลิปที่คัดมาแล้ว

### เพิ่มรูปใหม่หรือแก้ข้อมูล

1. เพิ่มโพสต์ใหม่ลงใน `_research/x_posts_raw.json` (ใช้ X search: `from:VIINX_Thailand filter:images since:YYYY-MM-DD`)
2. รัน `python -I scripts/fetch_events.py` (ถ้ามีงานใหม่ ใช้เวลาหลายนาทีเพราะ Idol Track จำกัดความถี่ และสคริปต์รอตาม Retry-After ให้เอง) แล้วรัน `python -I scripts/build_data.py` จาก root ของโปรเจกต์
3. รัน `npm run build` เพื่อเช็กว่าผ่าน แล้วค่อย commit

ถ้าเป็นเพลงใหม่ ให้เพิ่มรายการใน `songs` ของ `scripts/build_data.py` และวางคำอธิบาย MV ไว้ที่ `_research/desc_<youtubeId>.txt` เนื้อเพลงต้องเป็นฉบับทางการเท่านั้น

## Deploy

- ใช้ CLI: `vercel deploy --prod --yes` (ต้อง `vercel login` และ `vercel link` ไปที่โปรเจกต์ `viinx` ก่อน)
- **Auto rebuild** (ให้ตารางงานอัปเดตเอง): ใน Vercel ไปที่ Project → Settings → Git → Deploy Hooks สร้าง hook แล้วเอา URL ไปใส่เป็น GitHub secret ชื่อ `VERCEL_DEPLOY_HOOK` จากนั้น workflow จะรันตอน 06:00 และ 18:00 เวลาไทย

## กติกา

- ใช้เฉพาะข้อมูลจากช่องทางทางการ และใส่ลิงก์ที่มาทุกครั้ง
- ห้ามดาวน์โหลดรูปมาเก็บไว้ใน repo ให้ hotlink จาก X เท่านั้น
- ข้อมูลที่ยังไม่ยืนยัน (เช่น เพลงที่ยังไม่ปล่อยเป็นทางการ) ยังไม่ต้องใส่
