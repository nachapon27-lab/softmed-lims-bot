# ComfyUI Local Setup — Work Brief

เอกสารสรุปงานสำหรับนำไปรันต่อใน Claude Code บนเครื่อง PC
สร้างเมื่อ 2026-08-25 · เขียนจากการสำรวจข้อมูลใน session ก่อนหน้า

---

## 1. เป้าหมาย

ติดตั้งและปรับแต่ง ComfyUI ให้รันได้จริงบนโน้ตบุ๊กสเปกจำกัด (VRAM 4GB)
พร้อมวางรากฐานที่ต่อยอดเป็นสินค้า "ComfyUI ภาษาไทยพร้อมใช้ใน SSD" ได้ในอนาคต

งานแบ่งเป็น 2 เฟส

- **เฟส 1 (ทำก่อน)** — ทำให้เครื่องตัวเองรันได้ ใช้งานได้จริง
- **เฟส 2 (ทำทีหลัง)** — แปลงเป็น distribution พกพา ขายได้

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

## 3. สิ่งที่ต้องส่งมอบ (Deliverables)

### D1 — `run_lowvram.bat`

ไฟล์ launcher ที่ตั้ง flag ครบสำหรับ 4 GB วางทับ/คู่กับ `run_nvidia_gpu.bat` เดิม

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

---

### D2 — Workflow JSON สำหรับ 4 GB

ทำ workflow ที่ import แล้วรันได้เลย ไม่ต้องนั่งไล่ OOM เอง อย่างน้อย 2 ตัว

**W1 — SD1.5 base (ตัวเรียนรู้ระบบ / เร็วที่สุด)**
- 512×512 หรือ 768×768, 20 steps
- ต่อ upscale 2x ด้วย 4x-UltraSharp
- ถ้ามี LCM/Hyper-SD LoRA ให้ลด steps เหลือ 4-8

**W2 — SDXL / Illustrious GGUF (ตัวใช้งานจริง)**
- โหลดโมเดลด้วย node จาก **ComfyUI-GGUF** (`UnetLoaderGGUF`) ใช้ quant Q4_K_M
- CLIP โหลดแยกด้วย `DualCLIPLoader` **ตั้ง device = `cpu`** (ประหยัด VRAM ~1.5 GB)
- ความละเอียด **832×1216** (bucket มาตรฐาน SDXL) ไม่ใช่ 1024×1024
- **ใช้ `VAEDecodeTiled` แทน `VAEDecode` เสมอ** ตั้ง tile = 512
- batch size = 1 เสมอ

> จุด OOM อันดับหนึ่งบน 4 GB คือขั้น VAE decode ไม่ใช่ขั้น sampling — กฎข้อ `VAEDecodeTiled` ห้ามข้าม

**เกณฑ์ผ่าน**: กด Queue Prompt แล้วได้ภาพออกมาโดยไม่ OOM ทั้งสอง workflow

---

### D3 — `check_spec.py`

สคริปต์ตรวจสเปกเครื่องแล้วบอกว่ารันโมเดลไหนได้บ้าง

**ต้องอ่านให้ได้:**
- ชื่อ GPU, VRAM ทั้งหมด/ที่ว่าง, compute capability — ผ่าน `nvidia-smi --query-gpu=... --format=csv`
- เวอร์ชัน driver
- RAM ทั้งหมด/ที่ว่าง
- พื้นที่ดิสก์ว่างของไดรฟ์ที่ ComfyUI อยู่
- เวอร์ชัน torch + `torch.cuda.is_available()` + `torch.cuda.get_device_capability()`

**ต้อง output:**
- เขียน `profile.json` ระบุ tier: `4gb` / `8gb` / `12gb` / `16gb` / `24gb+`
- พิมพ์ตารางสรุปว่าโมเดลไหน "รันได้ / ก้ำกึ่ง / รันไม่ได้" บนเครื่องนี้
- เตือนถ้าเจอเงื่อนไขอันตราย เช่น RAM < 32 GB, ดิสก์ว่าง < 100 GB, ใช้แบตอยู่

สคริปต์นี้คือต้นแบบของ `first_run.py` ในเฟส 2 — เขียนให้แยกส่วน detect ออกจากส่วน report ตั้งแต่แรก

**เกณฑ์ผ่าน**: รันบนเครื่องนี้แล้วได้ tier = `4gb` และเตือนเรื่อง RAM 24 GB

---

## 4. ขั้นตอนติดตั้ง (ทำตามลำดับ)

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

### ขั้น 2 — วาง D1 (`run_lowvram.bat`) แล้วรันครั้งแรก

### ขั้น 3 — ลง custom nodes ผ่าน ComfyUI-Manager

| node | ใช้ทำอะไร |
|---|---|
| **ComfyUI-Manager** | ตัวจัดการ (มากับ portable บางรุ่นแล้ว) |
| **ComfyUI-GGUF** (city96) | หัวใจของงานนี้ — โหลดโมเดล quantize ได้ |
| **ComfyUI-KJNodes** | tiled VAE + memory management nodes |
| **rgthree-comfy** | จัดระเบียบ workflow |
| **AIGODLIKE-ComfyUI-Translation** | ทดลองงานแปลไทย (เตรียมเฟส 2) |

**สำคัญ**: ตั้ง ComfyUI-Manager ให้ **ปิด auto-update** และทำ snapshot (`snapshots/*.json`) ล็อก git commit ของทุก node ไว้ — node อัปเดตแล้ว workflow พังคือสาเหตุอันดับหนึ่งของปัญหา

### ขั้น 4 — โหลดเฉพาะโมเดลที่รันได้จริง

| ไฟล์ | ขนาด | หมายเหตุ |
|---|---|---|
| SD1.5 checkpoint (แนวที่ต้องการ) | ~2 GB | เร็วสุด ใช้เรียนรู้ระบบ |
| Illustrious / Pony **GGUF Q4_K_M** | ~2 GB | คุณภาพ SDXL ในงบ VRAM ที่ไหว |
| SDXL VAE fp16 | 160 MB | ต้องมีคู่กับ SDXL |
| CLIP-L / CLIP-G แยกไฟล์ | ~1.7 GB | โหลดขึ้น CPU ไม่กิน VRAM |
| Z-Image Turbo GGUF Q4 | ~3.5 GB | ก้ำกึ่ง ลองดู ถ้า OOM ก็ลบ |
| 4x-UltraSharp | 64 MB | upscale |

รวมไม่ถึง 12 GB

> **อย่าโหลด Flux / Qwen-Image / Wan / LTX มาเลย** — รันไม่ได้บน 4 GB แน่นอน เปลืองดิสก์เปล่า

### ขั้น 5 — ทดสอบแบบไต่ระดับ

อย่าเปิด workflow ใหญ่ทันที ทำตามลำดับ พร้อมเปิด `nvidia-smi -l 1` อีกหน้าต่างดู VRAM

1. SD1.5 @ 512×512, 20 steps → ควรได้ใน 20-30 วินาที
2. SD1.5 @ 768×768 + upscale
3. SDXL GGUF Q4 @ 832×1216 → คาดว่า 2-4 นาที/ภาพ
4. Z-Image Turbo Q4

### ลำดับการแก้เมื่อ OOM

ลดความละเอียด → เปลี่ยนเป็น `VAEDecodeTiled` → ย้าย CLIP ไป CPU → ลด quant (Q4→Q3) → `--novram`

---

## 5. ความคาดหวังที่สมจริง

| งาน | บนเครื่องนี้ | เวลาโดยประมาณ |
|---|---|---|
| SD1.5 @ 512 | ได้สบาย | 15-25 วิ/ภาพ |
| SDXL / Illustrious / Pony @ 1024 | ได้ ต้องปรับเยอะ | 2-4 นาที/ภาพ |
| Z-Image Turbo GGUF Q4 | ก้ำกึ่ง | 1-2 นาที/ภาพ |
| Flux / Qwen-Image / Qwen-Edit | **ไม่ได้** | — |
| Wan 2.2 ทุกขนาด | **ไม่ได้** | — |
| LTX ทุกเวอร์ชัน | **ไม่ได้** | — |
| ACE-Step (เพลง) | ก้ำกึ่ง กิน ~4 GB พอดีเป๊ะ | — |
| Upscale / RIFE | ได้ ช้ามาก | — |

ตัวเลขเวลาเป็นการประมาณจากอัตราส่วนสเปก **ไม่ใช่ผลวัดจริง** — ควรจับเวลาเองแล้วบันทึกไว้แทนที่ตัวเลขเหล่านี้

**ความร้อน**: Ryzen H + 3050 Ti แชร์ระบบระบายความร้อน รันติดกันเกิน 20 นาทีจะเริ่ม throttle เวลาข้างบนอาจยืดอีก 20-30%

---

## 6. ข้อควรระวังทางเทคนิค

1. **Ampere ไม่มี FP8 tensor cores** (มีตั้งแต่ Ada sm_89 ขึ้นไป) → โมเดล `fp8_e4m3` ประหยัด VRAM ได้ แต่ **ไม่เร็วขึ้น** เพราะต้อง upcast กลับเป็น fp16 ตอนคำนวณ → **บนเครื่องนี้ใช้ GGUF เท่านั้น**
2. **RAM 24 GB คือคอขวดตัวจริง** ไม่ใช่การ์ด ลองเช็คว่าเป็น 8 GB บัดกรี + 16 GB สล็อตหรือไม่ ถ้าใช่ เปลี่ยนตัว 16 เป็น 32 ได้เป็น 40 GB (Ryzen 6600H ใช้ DDR5 SODIMM)
3. ห้ามใส่ absolute path ลงใน workflow ถ้าคิดจะย้ายไป SSD ทีหลัง — ใช้ `--base-directory` + `extra_model_paths.yaml` แบบ relative ตั้งแต่แรก
4. ถ้าจะย้ายลง external SSD ให้ฟอร์แมตเป็น **NTFS ไม่ใช่ exFAT** (exFAT ไม่รองรับ symlink ที่ ComfyUI-Manager ใช้)

---

## 7. เฟส 2 — แปลงเป็น distribution (ยังไม่ทำตอนนี้ บันทึกไว้)

### โครงสร้างเป้าหมาย

```
E:\AIStudio\
├─ runtime\
│  ├─ python_embeded\
│  ├─ wheels\              ← offline wheel cache แยกตาม CUDA: cu124 / cu126 / cu128
│  └─ first_run.py         ← ต่อยอดจาก check_spec.py
├─ ComfyUI\
├─ models\                 ← แยกออกนอก ComfyUI ชี้ผ่าน extra_model_paths.yaml
├─ workflows\
├─ launcher\
└─ START.bat
```

### ปัญหาที่ต้องแก้ในเฟส 2

- **wheel set ชุดเดียวคุมไม่ได้ทั้ง 30/40 series และ 50 series** — Blackwell (sm_120) ต้องใช้ torch nightly cu128/cu130 + driver 570+ และ xFormers stable ยังไม่มี wheel sm_120 (ให้ข้าม xformers ใช้ SDPA + SageAttention แทน) → ต้องทำ 2 runtime profile แยก แล้วให้ `first_run.py` เลือกตาม compute capability
- **Drive letter เปลี่ยน (E: → F:) แล้วพังทั้งระบบ** — ห้ามมี absolute path ที่ไหนเลย
- **โหลดโมเดลผ่าน USB ช้า** — ควรมีปุ่มใน launcher ให้ copy โมเดลที่ใช้บ่อยลง NVMe ในเครื่อง

### ภาษาไทย

ComfyUI มี native i18n แล้ว รองรับ 14 ภาษา — **ไม่มีไทย**
โครงสร้าง: แต่ละ locale มี 4 ไฟล์ `main.json` / `nodeDefs.json` / `settings.json` / `commands.json`
โหลดแบบ lazy ผ่าน loader maps ใน `src/i18n.ts`
custom node แปลได้เองโดยใส่โฟลเดอร์ `locales/th/` แล้ว ComfyUI มี endpoint `/i18n` คอยรวบรวมให้

เลือกได้ 2 ทาง: ส่ง PR ภาษาไทยขึ้น upstream (ไม่ต้องดูแล fork) หรือ ship frontend build ที่ patch เอง (คุมได้เต็ม แต่เป็น derivative ของ GPL code ต้องเปิด source และต้อง merge ทุกครั้งที่ ComfyUI อัปเดต)

**นี่คือส่วนที่มีมูลค่าที่สุด** เพราะเป็นงานที่ทำเอง เป็นเจ้าของลิขสิทธิ์เอง ไม่ติด license ใคร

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
| Krea 2 | Community License (ฟรีถ้าทีม < 50 คน) | ต้องอ่านข้อ redistribution ก่อน |
| LTX-2 / 2.3 / 2.5 | Community License (ฟรีถ้ารายได้ < $10M) | ต้องอ่านเงื่อนไขส่งต่อ fine-tune |
| VibeVoice | MIT เดิม แต่ Microsoft ถอดโค้ดออกเอง ก.ย. 2025 | เสี่ยง |
| SDXL / Illustrious / Pony | OpenRAIL-M / Fair AI Public License | มี use-restriction ติดไปกับไฟล์ |
| LoRA จาก Civitai | แล้วแต่ผู้อัปโหลด | ส่วนใหญ่ห้ามขายต่อ |

**ทางออกที่ปลอดภัย**: ขาย runtime + workflow + launcher (ของที่ทำเอง) แล้วให้ downloader ดึง weights จากต้นทางตอน first run ให้ลูกค้ายอมรับ license เอง — ลดขนาดสินค้าจาก 200 GB ด้วย

---

## 8. ขอบเขต — สิ่งที่ไม่อยู่ในงานนี้

ไม่รวมในทุกเฟส:

- pipeline ที่เล็งไปที่ใบหน้าหรือรูปของบุคคลจริงที่ไม่ได้ให้ความยินยอม (face-swap คนอื่น, undressing รูปคนอื่น)
- เนื้อหาที่เกี่ยวกับผู้เยาว์ในบริบททางเพศ

**ไม่รวมเพราะไม่มีอะไรต้องทำ**: ComfyUI ไม่เคยมี safety checker ในตัวเลยสักเวอร์ชัน (เป็นของ diffusers / A1111 ยุคแรก) — คำโฆษณา "ถอดเซนเซอร์ออกหมดแล้ว" ที่เห็นตามตลาดคือการตลาด ไม่ใช่ฟีเจอร์ ไม่มีอะไรให้ถอด แค่เลือก checkpoint ที่ต้องการก็พอ

อยู่ในขอบเขตตามปกติ: การเลือก checkpoint เอง, สลับหน้าตัวเองหรือคนที่ยินยอม, virtual try-on กับรูปตัวเอง, LoRA ตัวละครที่สร้างขึ้นเอง

---

## 9. ลำดับงานที่แนะนำ

```
[ ] ขั้น 0  เตรียมเครื่อง (page file, sysmem fallback, power plan, เคลียร์ดิสก์)
[ ] D3      เขียน check_spec.py แล้วรัน — ยืนยันสเปกจริงก่อนลงอะไร
[ ] ขั้น 1  ลง ComfyUI Portable
[ ] D1      วาง run_lowvram.bat + run_novram.bat
[ ] ขั้น 3  ลง custom nodes + ทำ Manager snapshot
[ ] ขั้น 4  โหลดโมเดลตามตาราง
[ ] D2      ทำ workflow W1 (SD1.5) → ทดสอบ
[ ] D2      ทำ workflow W2 (SDXL GGUF) → ทดสอบ
[ ] ขั้น 5  ไต่ระดับทดสอบ + จับเวลาจริง บันทึกทับตัวเลขประมาณการในเอกสารนี้
```

---

## 10. แหล่งอ้างอิง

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
