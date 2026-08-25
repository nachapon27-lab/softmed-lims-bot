# ComfyUI Local Setup — Work Brief

เอกสารสรุปงานสำหรับนำไปรันต่อใน Claude Code บนเครื่อง PC
สร้าง 2026-08-25 · อัปเดตล่าสุด 2026-08-25 (เพิ่มสถาปัตยกรรมและ API reference)

---

## 1. เป้าหมาย

ติดตั้งและปรับแต่ง ComfyUI ให้รันได้จริงบนโน้ตบุ๊กสเปกจำกัด (VRAM 4GB)
แล้วค่อย ๆ ห่อด้วย UI ของตัวเอง จนใช้งานได้โดยไม่ต้องเห็น node graph

---

## 2. เครื่องเป้าหมาย

```
Device      DESKTOP-L515UUR
CPU         AMD Ryzen 5 6600H (6C/12T, 3.30 GHz, DDR5)
RAM         24.0 GB (23.2 GB usable)
GPU (dGPU)  NVIDIA RTX 3050 Ti Laptop — 4 GB GDDR6, 128-bit, 192 GB/s
            GA107, 2560 CUDA cores, compute capability sm_86, TGP 35-80W
GPU (iGPU)  AMD Radeon Graphics (486 MB) — ขับจอ ไม่ใช้กับ ComfyUI
Storage     ใช้ไป 1.34 TB จาก 1.82 TB  → เหลือว่างประมาณ 480 GB
OS          Windows 64-bit
```

**ข้อดี**: sm_86 เป็น Ampere ที่ PyTorch stable รองรับเต็ม ไม่ต้องใช้ nightly build
ไม่ต้องลง CUDA Toolkit เอง ไม่เจอปัญหา sm_120 แบบการ์ด RTX 50 series

**ข้อจำกัด**: VRAM 4 GB คือพื้นล่างสุด ทุกอย่างต้อง offload ลง RAM
เพราะเป็นโน้ตบุ๊ก จอต่อผ่าน iGPU (Optimus) → dGPU ไม่ต้องแบ่ง VRAM เลี้ยงจอ ได้ใช้เกือบเต็ม 4 GB

---

## 3. สถาปัตยกรรมและลำดับการพัฒนา

3 ทางเลือก — **เดินตามลำดับ A → B → C อย่ากระโดด**

| | รูปแบบ | แรงที่ต้องลง | เหมาะเมื่อ |
|---|---|---|---|
| **A** | ComfyUI ล้วน + workflow สำเร็จรูป | ต่ำ | ใช้เอง ยังลองไปเรื่อย ๆ |
| **B** | ComfyUI เป็น backend + หน้าเว็บของเราเอง | กลาง | **เป้าหมายหลัก** |
| **C** | Desktop app (Tauri) มี installer | สูง | ตอนจะขายจริงเท่านั้น |

### ทำไมยังไม่ทำ B ทันที

UI ที่ห่อ workflow ที่ยังไม่นิ่ง = ต้องรื้อทุกครั้งที่แก้ workflow
**ใช้ A จริงสัก 1-2 สัปดาห์ก่อน** พอรู้ว่าปุ่มไหนต้องปรับบ่อยจริง ๆ ค่อยห่อ
ตอนนั้นจะเหลือแค่ 5-6 ค่าที่ต้อง expose ไม่ใช่ 30 ค่า

### B ทำงานยังไง

```
┌─────────────────┐   HTTP    ┌──────────────────┐
│  หน้าเว็บของเรา   │──────────>│  ComfyUI :8188   │
│  (ภาษาไทย ฟอร์ม)  │<──────────│  (ไม่มี UI ให้เห็น)│
└─────────────────┘    ws      └──────────────────┘
        │
        └─ โหลด workflow JSON template แล้วแทนค่าที่ผู้ใช้กรอก
```

ComfyUI มี REST API อยู่แล้ว **ไม่ต้องแก้ตัวมันเลยแม้แต่บรรทัดเดียว**
รันเป็น backend เงียบ ๆ แล้วเขียนหน้าเว็บของเราคุยกับมัน

### ข้อดีที่ไม่ค่อยมีใครนึกถึง

ทำแบบนี้แล้ว **งานแปลไทยหายไปครึ่งหนึ่ง** เพราะ UI เป็นของเราเอง เขียนไทยตั้งแต่ต้น
ไม่ต้องแก้ locale JSON ของ ComfyUI ไม่ต้อง patch frontend ไม่เจอปัญหา GPL derivative

งาน i18n เหลือแค่กรณีเดียว: ถ้าอยากให้ผู้ใช้ระดับลึกที่เปิด node graph ที่ `:8188`
เห็นเมนูไทยด้วย — ค่อยทำทีหลัง ไม่เร่ง

และ **งาน B ทั้งหมดพัฒนาได้บนแล็ปท็อป 4GB** เพราะ FastAPI + HTML ไม่ใช้ GPU
จะเขียนตอนที่ ComfyUI กำลังเจนภาพอยู่ก็ยังได้

### Stack ที่เลือก

**Python + FastAPI + HTML หน้าเดียว** — ไม่ต้องมี npm ไม่ต้อง build ไม่ต้องลง Node.js
และถ้าวันหนึ่งจะไป C ตัว Tauri ใช้หน้าเว็บที่เขียนใน B ต่อได้เลย ไม่ต้องเขียนใหม่
(Tauri ไม่ใช่ Electron — ไฟล์ผลลัพธ์เล็กกว่าราว 10 เท่า)

---

## 4. สิ่งที่ต้องส่งมอบ (Deliverables)

### กลุ่ม 1 — ทำให้เครื่องรันได้ (เฟส A)

#### D1 — `run_lowvram.bat`

ไฟล์ launcher ที่ตั้ง flag ครบสำหรับ 4 GB วางคู่กับ `run_nvidia_gpu.bat` เดิม

```bat
.\python_embeded\python.exe -s ComfyUI\main.py --windows-standalone-build ^
  --lowvram --disable-smart-memory --use-pytorch-cross-attention --preview-method none
```

| flag | เหตุผล |
|---|---|
| `--lowvram` | ย้าย text encoder + block ที่ไม่ได้ใช้ไปพักบน RAM — จำเป็นบน 4 GB |
| `--disable-smart-memory` | คืน VRAM ทันทีหลังใช้เสร็จ ไม่แคชค้าง |
| `--use-pytorch-cross-attention` | ใช้ SDPA ในตัว torch เสถียรกว่า xformers และไม่ต้องลงเพิ่ม |
| `--preview-method none` | ปิด preview ระหว่าง sampling ประหยัด VRAM หลายร้อย MB |

เพิ่ม `run_novram.bat` อีกตัวที่ใช้ `--novram` ไว้เป็น fallback เวลา OOM

**เกณฑ์ผ่าน**: ดับเบิลคลิกแล้วเซิร์ฟเวอร์ขึ้น เปิด `http://127.0.0.1:8188` ได้ ไม่มี error

#### D2 — Workflow JSON สำหรับ 4 GB

**W1 — SD1.5 base (ตัวเรียนรู้ระบบ / เร็วที่สุด)**
- 512×512 หรือ 768×768, 20 steps → ต่อ upscale 2x ด้วย 4x-UltraSharp
- ถ้ามี LCM/Hyper-SD LoRA ให้ลด steps เหลือ 4-8

**W2 — SDXL / Illustrious GGUF (ตัวใช้งานจริง)**
- โหลดโมเดลด้วย `UnetLoaderGGUF` จาก **ComfyUI-GGUF** ใช้ quant Q4_K_M
- CLIP โหลดแยกด้วย `DualCLIPLoader` **ตั้ง device = `cpu`** (ประหยัด VRAM ~1.5 GB)
- ความละเอียด **832×1216** (bucket มาตรฐาน SDXL) ไม่ใช่ 1024×1024
- **ใช้ `VAEDecodeTiled` แทน `VAEDecode` เสมอ** ตั้ง tile = 512
- batch size = 1 เสมอ

> จุด OOM อันดับหนึ่งบน 4 GB คือขั้น VAE decode ไม่ใช่ขั้น sampling — กฎ `VAEDecodeTiled` ห้ามข้าม

**ทุก workflow ต้องตั้ง title ให้ node ที่จะแก้ค่าผ่าน API** (ดูหัวข้อ 8)

**เกณฑ์ผ่าน**: กด Queue Prompt แล้วได้ภาพโดยไม่ OOM ทั้งสอง workflow

#### D3 — `check_spec.py`

สคริปต์ตรวจสเปกเครื่องแล้วบอกว่ารันโมเดลไหนได้บ้าง

**ต้องอ่านให้ได้:**
- ชื่อ GPU, VRAM ทั้งหมด/ที่ว่าง, compute capability — ผ่าน `nvidia-smi --query-gpu=... --format=csv`
- เวอร์ชัน driver
- RAM ทั้งหมด/ที่ว่าง
- พื้นที่ดิสก์ว่างของไดรฟ์ที่ ComfyUI อยู่
- เวอร์ชัน torch + `torch.cuda.is_available()` + `torch.cuda.get_device_capability()`

**ต้อง output:**
- เขียน `profile.json` ระบุ tier: `4gb` / `8gb` / `12gb` / `16gb` / `24gb+`
- พิมพ์ตารางว่าโมเดลไหน "รันได้ / ก้ำกึ่ง / รันไม่ได้" บนเครื่องนี้
- เตือนถ้าเจอ RAM < 32 GB, ดิสก์ว่าง < 100 GB, หรือกำลังใช้แบตอยู่

เขียนให้ **แยกส่วน detect ออกจากส่วน report** ตั้งแต่แรก จะได้เอาส่วน detect ไปใช้ใน UI ต่อได้

**เกณฑ์ผ่าน**: รันบนเครื่องนี้แล้วได้ tier = `4gb` และเตือนเรื่อง RAM 24 GB

---

### กลุ่ม 2 — Face swap (หน้าตัวเอง / คนที่ยินยอม)

งานนี้เป็นหนึ่งในไม่กี่อย่างที่ 4 GB ทำได้จริง เพราะโมเดลเล็ก (~530 MB) ไม่ใช่ diffusion

**4 วิธี เรียงตามความหนัก**

| วิธี | VRAM | คุณภาพ | ใช้บนเครื่องนี้ |
|---|---|---|---|
| ReActor / inswapper | ~1 GB (CPU ได้ด้วย) | ปานกลาง — output 128px ต้อง restore ต่อ | ✅ |
| IP-Adapter FaceID / PuLID | 8-12 GB | ดี | ❌ |
| InstantID (SDXL) | 12 GB+ | ดีมาก | ❌ |
| **เทรน LoRA หน้าตัวเอง** | เทรน 8-12 GB / ใช้ 4 GB | **ดีที่สุด** | เทรนบน cloud แล้วเอา LoRA มาใช้ที่เครื่อง ✅ |

#### D4 — Workflow ภาพนิ่ง: ReActor + face restore

- โหลดภาพต้นทาง + ภาพหน้า → swap → `GFPGAN` หรือ `CodeFormer` ปรับความคมหน้า
- expose `face_index` (เลือกหน้าไหนถ้ามีหลายคน) และ `restore_visibility` (ผสมกลับกี่ %)
- ตั้ง provider เป็น CPU สำรองไว้ เผื่อ VRAM ตึงตอนใช้ร่วมกับ SDXL
- **คาด ~5-15 วินาที/ภาพ**

#### D5 — `swap_video.py`

ReActor ทำวิดีโอตรง ๆ ใน ComfyUI จะกิน RAM มหาศาลเพราะโหลดทุกเฟรมเข้า memory
ทางที่รอดบน RAM 24 GB คือทำนอก ComfyUI:

```
ffmpeg แตกเฟรม → swap ทีละเฟรม (chunk 200-500) → ffmpeg ประกอบกลับ + คงเสียงเดิม
```

ต้องมี:
- **resume ได้** — เขียน `progress.json` ถ้าดับกลางทางรันต่อจากเฟรมเดิม
- คงเสียงต้นฉบับ (`-c:a copy`)
- **คาด ~1-3 วินาที/เฟรม → วิดีโอ 1 นาที @24fps (1,440 เฟรม) ประมาณ 25-70 นาที**

ข้อจำกัดที่ต้องรู้ล่วงหน้า: swap ทีละเฟรมจะมี **flicker** ตอนหน้าหันเร็วหรือมีมือบัง
แก้ได้บางส่วนด้วยการ smooth ค่า landmark ข้ามเฟรม แต่ไม่หายสนิท

#### D6 — ชุดเทรน LoRA หน้าตัวเอง

- `prep_dataset.py` — crop เป็น 768/1024, ตรวจว่าหน้าชัดพอ, ตัดรูปเบลอ/ซ้ำ, gen caption
- config สำหรับ kohya_ss / OneTrainer พร้อมค่าที่ใช้ได้จริง (rank, LR, steps ตามจำนวนรูป)
- คู่มือเช่า RunPod/Vast รันเทรน แล้วดึง `.safetensors` กลับมา (ครั้งละราว $1-3)
- Workflow ใช้งาน LoRA ที่เครื่องตัวเอง (4 GB รันได้สบาย)

ต้องการรูปตัวเอง 20-30 รูป มุมหลากหลาย แสงต่างกัน ไม่ใส่แว่น/หมวกทุกรูป

#### D7 — ตัวช่วยเรื่องหลักฐาน (ถ้าจะเผยแพร่)

- log ว่าไฟล์ output ตัวไหนใช้ source อะไร วันเวลาไหน → `provenance.jsonl`
- ฝัง metadata ว่าสร้างด้วย AI
- ถ้าสลับหน้าคนอื่นที่ยินยอม เก็บข้อความที่เขาตอบตกลงไว้สักที่

**หมายเหตุ license**: โมเดล `inswapper_128.onnx` ของ InsightFace **ห้ามใช้เชิงพาณิชย์**
ใช้ส่วนตัวไม่มีปัญหา แต่ถ้าจะทำสินค้าขายต้องหาตัวอื่นแทน

**หมายเหตุคุณภาพ**: inswapper ให้ output แค่ 128×128 แล้วขยาย
ถ้าภาพต้นทางหน้าใหญ่เต็มเฟรมจะเห็นว่าหน้าเบลอกว่าส่วนอื่น — ต้องพึ่ง face restore เสมอ
อยากได้คมจริงต้องไปทาง LoRA (D6)

---

### กลุ่ม 3 — App layer (เฟส B)

#### D8 — `comfy_client.py`

หุ้ม ComfyUI API 4 endpoint (รายละเอียดหัวข้อ 8) ให้เรียกง่าย:

```python
class ComfyClient:
    def upload_image(self, path) -> str          # คืนชื่อไฟล์ที่ ComfyUI เก็บไว้
    def queue(self, workflow: dict) -> str       # คืน prompt_id
    def wait(self, prompt_id, on_progress=None)  # ฟัง ws จนเสร็จ
    def outputs(self, prompt_id) -> list[bytes]  # ดึงภาพผลลัพธ์
```

#### D9 — `server.py` + `static/index.html`

FastAPI ราว 200 บรรทัด + หน้าเว็บไทยหน้าเดียว

```
app/
├─ server.py
├─ comfy_client.py
├─ static/index.html
└─ workflows/
   ├─ txt2img.api.json
   ├─ faceswap.api.json
   └─ manifest.json      ← เพิ่ม workflow ใหม่ได้โดยไม่ต้องแก้โค้ด
```

`manifest.json` หน้าตาแบบนี้:

```json
{
  "faceswap": {
    "ชื่อ": "สลับหน้า",
    "ไฟล์": "faceswap.api.json",
    "ช่องกรอก": [
      {"id": "INPUT_IMG", "ชนิด": "image",  "ป้าย": "ภาพต้นทาง"},
      {"id": "FACE_IMG",  "ชนิด": "image",  "ป้าย": "ภาพใบหน้า"},
      {"id": "RESTORE",   "ชนิด": "slider", "ป้าย": "ความคมของหน้า", "ค่า": 0.8}
    ]
  }
}
```

**เริ่มจาก workflow เดียวก่อน (txt2img) ให้ครบวงจร** แล้วค่อยเพิ่มตัวอื่นผ่าน manifest

#### D10 — `START.bat`

เปิด ComfyUI (headless) + app + เบราว์เซอร์ ทีเดียวจบ พร้อมรอให้ ComfyUI พร้อมก่อนเปิดหน้าเว็บ

---

## 5. ขั้นตอนติดตั้ง (ทำตามลำดับ)

### ขั้น 0 — เตรียมเครื่อง (ข้ามไม่ได้)

1. เคลียร์ดิสก์ให้เหลือ **อย่างน้อย 150 GB** หรือลง ComfyUI บน external SSD
2. **ตั้ง Page File เป็น fixed 48-64 GB**
   `Control Panel → System → Advanced system settings → Performance Settings → Advanced → Virtual Memory`
   เหตุผล: VRAM 4 GB แปลว่าทุกอย่าง offload ลง RAM 24 GB ซึ่งเต็มบ่อย ถ้า page file เป็น auto Windows ขยายไม่ทัน แล้ว ComfyUI crash
3. **NVIDIA Control Panel → Manage 3D settings → CUDA - Sysmem Fallback Policy → Prefer No Sysmem Fallback**
   เหตุผล: ให้ OOM ตรง ๆ ดีกว่าช้าลง 20 เท่าโดยไม่รู้สาเหตุ
4. **เสียบปลั๊กเสมอ + Power plan = Best performance** (ใช้แบต GPU จะถูกลดไฟเหลือครึ่ง)
5. อัปเดตไดรเวอร์ NVIDIA (Studio driver เพียงพอ)

### ขั้น 1 — ลง ComfyUI Portable

โหลด `ComfyUI_windows_portable_nvidia.7z` จาก GitHub release ของ Comfy-Org
แตกไฟล์วางบนไดรฟ์ที่มีที่ว่าง — มี Python embedded + torch มาให้ครบ **ไม่ต้องลง Python เอง**

### ขั้น 2 — วาง D1 แล้วรันครั้งแรก

### ขั้น 3 — ลง custom nodes ผ่าน ComfyUI-Manager

| node | ใช้ทำอะไร |
|---|---|
| **ComfyUI-Manager** | ตัวจัดการ (มากับ portable บางรุ่นแล้ว) |
| **ComfyUI-GGUF** (city96) | หัวใจของงานนี้ — โหลดโมเดล quantize ได้ |
| **ComfyUI-KJNodes** | tiled VAE + memory management nodes |
| **rgthree-comfy** | จัดระเบียบ workflow |
| **ComfyUI-ReActor** | face swap (D4/D5) |

**สำคัญ**: ตั้ง ComfyUI-Manager ให้ **ปิด auto-update** และทำ snapshot (`snapshots/*.json`)
ล็อก git commit ของทุก node ไว้ — node อัปเดตแล้ว workflow พังคือสาเหตุอันดับหนึ่งของปัญหา

### ขั้น 4 — โหลดเฉพาะโมเดลที่รันได้จริง

| ไฟล์ | ขนาด | หมายเหตุ |
|---|---|---|
| SD1.5 checkpoint | ~2 GB | เร็วสุด ใช้เรียนรู้ระบบ |
| Illustrious / Pony **GGUF Q4_K_M** | ~2 GB | คุณภาพ SDXL ในงบ VRAM ที่ไหว |
| SDXL VAE fp16 | 160 MB | ต้องมีคู่กับ SDXL |
| CLIP-L / CLIP-G แยกไฟล์ | ~1.7 GB | โหลดขึ้น CPU ไม่กิน VRAM |
| Z-Image Turbo GGUF Q4 | ~3.5 GB | ก้ำกึ่ง ลองดู ถ้า OOM ก็ลบ |
| 4x-UltraSharp | 64 MB | upscale |
| inswapper_128 + GFPGAN | ~600 MB | สำหรับ D4/D5 |

รวมไม่ถึง 13 GB

> **อย่าโหลด Flux / Qwen-Image / Wan / LTX มาเลย** — รันไม่ได้บน 4 GB แน่นอน เปลืองดิสก์เปล่า

### ขั้น 5 — ทดสอบแบบไต่ระดับ

อย่าเปิด workflow ใหญ่ทันที พร้อมเปิด `nvidia-smi -l 1` อีกหน้าต่างดู VRAM

1. SD1.5 @ 512×512, 20 steps → ควรได้ใน 20-30 วินาที
2. SD1.5 @ 768×768 + upscale
3. SDXL GGUF Q4 @ 832×1216 → คาด 2-4 นาที/ภาพ
4. Z-Image Turbo Q4
5. ReActor face swap ภาพนิ่ง

### ลำดับการแก้เมื่อ OOM

ลดความละเอียด → เปลี่ยนเป็น `VAEDecodeTiled` → ย้าย CLIP ไป CPU → ลด quant (Q4→Q3) → `--novram`

---

## 6. ความคาดหวังที่สมจริง

| งาน | บนเครื่องนี้ | เวลาโดยประมาณ |
|---|---|---|
| SD1.5 @ 512 | ได้สบาย | 15-25 วิ/ภาพ |
| SDXL / Illustrious / Pony @ 1024 | ได้ ต้องปรับเยอะ | 2-4 นาที/ภาพ |
| Z-Image Turbo GGUF Q4 | ก้ำกึ่ง | 1-2 นาที/ภาพ |
| ReActor face swap (ภาพนิ่ง) | ได้สบาย | 5-15 วิ/ภาพ |
| ReActor face swap (วิดีโอ) | ได้ ผ่านสคริปต์นอก ComfyUI | 1-3 วิ/เฟรม |
| Flux / Qwen-Image / Qwen-Edit | **ไม่ได้** | — |
| Wan 2.2 ทุกขนาด | **ไม่ได้** | — |
| LTX ทุกเวอร์ชัน | **ไม่ได้** | — |
| ACE-Step (เพลง) | ก้ำกึ่ง กิน ~4 GB พอดีเป๊ะ | — |

ตัวเลขเวลาเป็นการประมาณจากอัตราส่วนสเปก **ไม่ใช่ผลวัดจริง**
ควรจับเวลาเองแล้วเขียนทับตัวเลขเหล่านี้

**ความร้อน**: Ryzen H + 3050 Ti แชร์ระบบระบายความร้อน รันติดกันเกิน 20 นาทีจะเริ่ม throttle
เวลาข้างบนอาจยืดอีก 20-30%

---

## 7. ข้อควรระวังทางเทคนิค

1. **Ampere ไม่มี FP8 tensor cores** (มีตั้งแต่ Ada sm_89 ขึ้นไป) → โมเดล `fp8_e4m3` ประหยัด VRAM ได้ แต่ **ไม่เร็วขึ้น** เพราะต้อง upcast กลับเป็น fp16 ตอนคำนวณ → **บนเครื่องนี้ใช้ GGUF เท่านั้น**
2. **RAM 24 GB คือคอขวดตัวจริง** ไม่ใช่การ์ด ลองเช็คว่าเป็น 8 GB บัดกรี + 16 GB สล็อตหรือไม่ ถ้าใช่ เปลี่ยนตัว 16 เป็น 32 ได้เป็น 40 GB (Ryzen 6600H ใช้ DDR5 SODIMM)
3. ห้ามใส่ absolute path ลงใน workflow ถ้าคิดจะย้ายไป SSD ทีหลัง — ใช้ `--base-directory` + `extra_model_paths.yaml` แบบ relative ตั้งแต่แรก
4. ถ้าจะย้ายลง external SSD ให้ฟอร์แมตเป็น **NTFS ไม่ใช่ exFAT** (exFAT ไม่รองรับ symlink ที่ ComfyUI-Manager ใช้)

---

## 8. ComfyUI API Reference (สำหรับเฟส B)

### Endpoint ที่ใช้จริงมีแค่ 4 ตัว

| endpoint | ทำอะไร |
|---|---|
| `POST /upload/image` | อัปโหลดรูป input (multipart) คืนชื่อไฟล์ที่ ComfyUI เก็บ |
| `POST /prompt` | ส่ง workflow เข้าคิว body = `{"prompt": <api_json>, "client_id": "..."}` คืน `prompt_id` |
| `WS /ws?clientId=xxx` | ฟัง progress real-time (event `progress`, `executing`, `executed`) |
| `GET /history/{prompt_id}` → `GET /view?filename=..&subfolder=..&type=output` | ดึงชื่อไฟล์ผลลัพธ์ แล้วโหลดภาพ |

### กฎการทำ workflow template

**1. Export ต้องเลือก `Export (API)` ไม่ใช่ Save ธรรมดา** — คนละฟอร์แมต
ตัว API format ไม่มีข้อมูลตำแหน่ง node แต่มี `inputs` ที่แก้ค่าได้ตรง ๆ

**2. ตั้ง title ให้ node ที่ต้องแก้ค่า** (คลิกขวาที่ node → Title) เป็นชื่อคงที่เช่น
`PROMPT`, `NEGATIVE`, `SEED`, `INPUT_IMG`, `FACE_IMG`, `STEPS`

**อย่าอ้างอิงด้วย node ID** เพราะ ID เปลี่ยนทุกครั้งที่แก้ workflow

**3. แทนค่าด้วยการวนหา title:**

```python
import json, random, requests, uuid

wf = json.load(open("workflows/txt2img.api.json"))
client_id = str(uuid.uuid4())

for node in wf.values():
    title = node.get("_meta", {}).get("title", "")
    if title == "PROMPT":
        node["inputs"]["text"] = user_prompt
    elif title == "SEED":
        node["inputs"]["seed"] = random.randint(0, 2**32 - 1)
    elif title == "INPUT_IMG":
        node["inputs"]["image"] = uploaded_filename

r = requests.post("http://127.0.0.1:8188/prompt",
                  json={"prompt": wf, "client_id": client_id})
prompt_id = r.json()["prompt_id"]
```

### ข้อควรระวัง

- ComfyUI ต้องรันด้วย `--listen 127.0.0.1` (ค่า default อยู่แล้ว) — **อย่าเปิด `0.0.0.0`** ถ้าไม่ได้ตั้งใจให้เครื่องอื่นเข้าถึง
- `client_id` ต้องเป็นตัวเดียวกันทั้งใน `/prompt` และ `/ws` ไม่งั้นจะไม่ได้ event
- event `executed` จะมี `output.images[]` บอก `filename` / `subfolder` / `type` เอาไปต่อ `/view` ได้เลย
- ถ้าคิวยาว `/prompt` จะคืนทันทีแต่ยังไม่รัน ต้องรอ ws เสมอ อย่า poll `/history` ถี่ ๆ

---

## 9. เฟส C — distribution (บันทึกไว้ ยังไม่ทำ)

### โครงสร้างเป้าหมาย

```
E:\AIStudio\
├─ runtime\
│  ├─ python_embeded\
│  ├─ wheels\              ← offline wheel cache แยกตาม CUDA: cu124 / cu126 / cu128
│  └─ first_run.py         ← ต่อยอดจาก check_spec.py (D3)
├─ ComfyUI\
├─ models\                 ← แยกออกนอก ComfyUI ชี้ผ่าน extra_model_paths.yaml
├─ app\                    ← D8-D10
├─ workflows\
└─ START.bat
```

### ปัญหาที่ต้องแก้

- **wheel set ชุดเดียวคุมไม่ได้ทั้ง 30/40 series และ 50 series** — Blackwell (sm_120) ต้องใช้ torch nightly cu128/cu130 + driver 570+ และ xFormers stable ยังไม่มี wheel sm_120 (ให้ข้าม xformers ใช้ SDPA + SageAttention แทน) → ต้องทำ 2 runtime profile แยก แล้วให้ `first_run.py` เลือกตาม compute capability
- **Drive letter เปลี่ยน (E: → F:) แล้วพังทั้งระบบ** — ห้ามมี absolute path ที่ไหนเลย
- **โหลดโมเดลผ่าน USB ช้า** — ควรมีปุ่มใน launcher ให้ copy โมเดลที่ใช้บ่อยลง NVMe ในเครื่อง

### ถ้าจะทำ node graph เป็นไทยด้วย

ComfyUI มี native i18n รองรับ 14 ภาษา — **ไม่มีไทย**
แต่ละ locale มี 4 ไฟล์ `main.json` / `nodeDefs.json` / `settings.json` / `commands.json`
โหลดแบบ lazy ผ่าน loader maps ใน `src/i18n.ts`
custom node แปลเองได้โดยใส่โฟลเดอร์ `locales/th/` แล้ว ComfyUI มี endpoint `/i18n` รวบรวมให้

เลือกได้ 2 ทาง: ส่ง PR ภาษาไทยขึ้น upstream (ไม่ต้องดูแล fork)
หรือ ship frontend build ที่ patch เอง (คุมได้เต็ม แต่เป็น derivative ของ GPL code ต้องเปิด source และ merge ทุกครั้งที่ ComfyUI อัปเดต)

**หมายเหตุ**: ถ้าทำเฟส B (UI ของเราเอง) แล้ว งานนี้ไม่จำเป็นสำหรับผู้ใช้ทั่วไป

### License audit — ทำไว้แล้ว ใช้ได้เลย

| โมเดล | License | แจกจ่ายพร้อมสินค้าได้ไหม |
|---|---|---|
| ComfyUI | GPL-3.0 | ได้ ต้องแนบ source + license และห้ามห้ามลูกค้าแจกต่อ |
| Wan 2.2 | Apache-2.0 | ได้ |
| Qwen-Image / Qwen-Image-Edit | Apache-2.0 | ได้ |
| Z-Image Turbo | Apache-2.0 | ได้ |
| ACE-Step | Apache-2.0 | ได้ |
| **FLUX.2 [dev]** | Non-Commercial v2.0 | **ไม่ได้** — ห้าม sublicense/แจกจ่ายต่อ |
| **Ideogram 4.0** (checkpoint NF4/FP8 บน HF) | non-commercial | **ไม่ได้** |
| **inswapper_128 (InsightFace)** | non-commercial | **ไม่ได้** — ใช้ส่วนตัวได้เท่านั้น |
| Krea 2 | Community License (ฟรีถ้าทีม < 50 คน) | ต้องอ่านข้อ redistribution ก่อน |
| LTX-2 / 2.3 / 2.5 | Community License (ฟรีถ้ารายได้ < $10M) | ต้องอ่านเงื่อนไขส่งต่อ fine-tune |
| VibeVoice | MIT เดิม แต่ Microsoft ถอดโค้ดออกเอง ก.ย. 2025 | เสี่ยง |
| SDXL / Illustrious / Pony | OpenRAIL-M / Fair AI Public License | มี use-restriction ติดไปกับไฟล์ |
| LoRA จาก Civitai | แล้วแต่ผู้อัปโหลด | ส่วนใหญ่ห้ามขายต่อ |

**ทางออกที่ปลอดภัย**: ขาย runtime + workflow + launcher (ของที่ทำเอง)
แล้วให้ downloader ดึง weights จากต้นทางตอน first run ให้ลูกค้ายอมรับ license เอง
ลดขนาดสินค้าจาก 200 GB ด้วย

---

## 10. ขอบเขต

ไม่รวมในทุกเฟส:

- pipeline ที่เล็งไปที่ใบหน้าหรือรูปของบุคคลจริงที่ไม่ได้ให้ความยินยอม
- เนื้อหาที่เกี่ยวกับผู้เยาว์ในบริบททางเพศ

**ไม่รวมเพราะไม่มีอะไรต้องทำ**: ComfyUI ไม่เคยมี safety checker ในตัวเลยสักเวอร์ชัน
(เป็นของ diffusers / A1111 ยุคแรก) — คำโฆษณา "ถอดเซนเซอร์ออกหมดแล้ว" ที่เห็นตามตลาด
คือการตลาด ไม่ใช่ฟีเจอร์ ไม่มีอะไรให้ถอด แค่เลือก checkpoint ที่ต้องการก็พอ

อยู่ในขอบเขตตามปกติ: เลือก checkpoint เอง, สลับหน้าตัวเองหรือคนที่ยินยอม (D4-D7),
virtual try-on กับรูปตัวเอง, LoRA ตัวละครที่สร้างขึ้นเอง

---

## 11. ลำดับงานที่แนะนำ

```
เฟส A — ทำให้รันได้
[ ] ขั้น 0  เตรียมเครื่อง (page file, sysmem fallback, power plan, เคลียร์ดิสก์)
[ ] D3      เขียน check_spec.py แล้วรัน — ยืนยันสเปกจริงก่อนลงอะไร
[ ] ขั้น 1  ลง ComfyUI Portable
[ ] D1      วาง run_lowvram.bat + run_novram.bat
[ ] ขั้น 3  ลง custom nodes + ทำ Manager snapshot
[ ] ขั้น 4  โหลดโมเดลตามตาราง
[ ] D2      ทำ workflow W1 (SD1.5) → ทดสอบ
[ ] D2      ทำ workflow W2 (SDXL GGUF) → ทดสอบ
[ ] ขั้น 5  ไต่ระดับทดสอบ + จับเวลาจริง เขียนทับตัวเลขในหัวข้อ 6
[ ] D4      workflow face swap ภาพนิ่ง

--- ใช้จริง 1-2 สัปดาห์ ให้ workflow นิ่งก่อน ---

เฟส B — ห่อด้วย UI ของตัวเอง
[ ] D8      comfy_client.py
[ ] D9      server.py + index.html — เริ่มจาก txt2img ตัวเดียวให้ครบวงจร
[ ] D9      เพิ่ม face swap ผ่าน manifest.json
[ ] D10     START.bat เปิดทุกอย่างทีเดียว
[ ] D5      swap_video.py (ถ้าต้องการวิดีโอ)
[ ] D6      ชุดเทรน LoRA (ถ้าอยากได้คุณภาพสูงสุด)
```

---

## 12. แหล่งอ้างอิง

- ComfyUI LICENSE (GPL-3.0) — https://github.com/comfyanonymous/ComfyUI/blob/master/LICENSE
- ComfyUI native localization (i18n) — https://blog.comfy.org/p/native-localization-support-i18n
- ComfyUI custom node i18n docs — https://docs.comfy.org/custom-nodes/i18n
- Blackwell / RTX 50 series support thread — https://github.com/Comfy-Org/ComfyUI/discussions/6643
- FLUX [dev] Non-Commercial License — https://bfl.ai/legal/non-commercial-license-terms
- Wan2.2 LICENSE (Apache-2.0) — https://github.com/Wan-Video/Wan2.2/blob/main/LICENSE.txt
- Z-Image-Turbo (HuggingFace) — https://huggingface.co/Tongyi-MAI/Z-Image-Turbo
- Qwen-Image — https://github.com/QwenLM/Qwen-Image
- ACE-Step — https://github.com/ace-step/ACE-Step
- LTX-2 (Lightricks) — https://github.com/Lightricks/LTX-2
- RTX 3050 Ti Laptop review (TechSpot) — https://www.techspot.com/review/2297-geforce-rtx-3050-ti-laptop/
