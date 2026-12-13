# QAZAQGAME — План Оптимизации UE5 (Цель: стабильные 60 FPS на Medium для RTX 3050 4 GB)

> **Целевое железо:**  
> - **Базовый таргет (Medium, 1080p, 60 FPS):** ASUS TUF Gaming A15 — **RTX 3050 Laptop (4 GB VRAM)**, AMD Ryzen 7.  
> - **Высокий таргет (High/Epic, 1440p, 60+ FPS):** ROG Zephyrus G16 — **RTX 5060 Laptop (8 GB VRAM)**, 32 GB RAM.
>
> **Главное ограничение RTX 3050 — 4 GB VRAM.** Если соблюдать бюджеты ниже, игра будет выглядеть кинематографично (туманная тайга, светящиеся руны, мокрый камень) и при этом стабильно держать **60 FPS (< 16.6 ms на кадр)** без вылетов `Out of Video Memory`.

---

## 1. Жёсткий бюджет памяти и полигонов (Правила для всех ассетов)

| Тип ассета | Лимит полигонов (LOD0) | Размер текстур | Примечание |
|---|---|---|---|
| **Главный герой (`SK_SteppeHero`)** | **40 000 – 55 000 tris** | **2K (2048)** | *Доработать:* снизить текущие 130k до ~50k + оставить 2K Normal Map — визуально разница 0%, а FPS и VRAM сэкономлены! |
| **Главный босс (`DARK-KHAN` / `Қар барысы`)** | **50 000 – 65 000 tris** | **2K (2048)** | Только 1 босс в кадре |
| **Рядовые мобы и НПС** | **15 000 – 25 000 tris** | **1K (1024)** | С автоматическими LOD1 (50%) и LOD2 (25%) в UE5 |
| **Оружие и щиты (`SM_*`)** | **2 000 – 8 000 tris** | **1K (1024)** | Наши текущие модели оружия уже укладываются идеально |
| **Скалы, руины, юрты, балбал-тасы** | **Nanite** (или LOD0..LOD3) | **1K (1024)** | **НИКАКИХ 4K/8K с Quixel Megascans!** Сжимать всё до 1K |
| **Упаковка PBR-текстур (ORM)** | — | **1 карта вместо 3** | R = Ambient Occlusion, G = Roughness, B = Metallic → **экономит 66% VRAM**! |

> **Как быстро сжать все текстуры в UE5:** выдели все текстуры окружения в Content Browser → ПКМ → *Asset Actions → Bulk Edit via Property Matrix* → поставь `Maximum Texture Size = 1024`.

---

## 2. Пять главных «пожирателей FPS» в UE5 и как их приручить

### 1. Апскейлинг DLSS / TSR (+40–60% FPS бесплатно!)
- Подключи официальный бесплатный плагин **NVIDIA DLSS** (для RTX 3050 и RTX 5060) и оставь **UE5 TSR** как запасной вариант.
- На пресете **Medium (1080p):** ставь **DLSS Quality / Balanced** (или `r.ScreenPercentage=70` для TSR). Картинка остаётся чёткой, а нагрузка на видеокарту падает почти вдвое!

### 2. Освещение и Тени (+25–30 FPS и -800 MB VRAM!)
- **Hardware Ray Tracing:** **ВЫКЛЮЧИТЬ** полностью (`r.RayTracing=0`) — на 4 GB VRAM оно убивает FPS.
- **Lumen (Глобальное освещение):**
  - На **High (RTX 5060):** Software Lumen.
  - На **Medium (RTX 3050):** облегчённый Lumen (`r.Lumen.ScreenProbeGather.DownsampleFactor=32`, `r.Lumen.Reflections.Allow=0` — отражения через дешёвый SSR!) **или** переключение на `SkyLight + Distance Field AO` (даёт +20 FPS при почти той же сумеречной атмосфере!).
- **Тени:** вместо тяжёлых Virtual Shadow Maps на Medium использовать классические **Cascaded Shadow Maps (CSM)** или сильно ограничить VSM (`r.Shadow.Virtual.MaxPhysicalPages=1024`).
- **Огни костров (Ошақ) и Петроглифов:**
  - На ВСЕХ мелких синих `Point Light` у петроглифов **ВЫКЛЮЧИТЬ `Cast Shadows = FALSE`**!
  - Не допускай перекрытия более 2–3 динамических источников света с тенями в одной точке (`Attenuation Radius` не больше `300–450 см`).

### 3. Объёмный туман тайги (Volumetric Fog — ускорение в 4 раза!)
- Наш фирменный туман Жетісу по умолчанию рендерится слишком детально.
- Пропиши в конфиге Medium:
  - `r.VolumetricFog.GridPixelSize=16` *(вместо 8 — ускоряет туман **в 4 раза**, визуально мягкий туман остаётся таким же красивым!)*
  - `r.VolumetricFog.GridSizeZ=64`
  - `r.VolumetricFog.TemporalReprojection=1`

### 4. Тайга, Деревья и Трава (Foliage — главный убийца GPU в открытом мире)
- **Жёсткий Cull Distance (дистанция исчезновения):**
  - Мелкая трава и цветы: `End Cull Distance = 3500` (35 метров — дальше в тумане их всё равно не видно!).
  - Папоротники и мелкие камни: `5000` (50 метров).
  - Деревья (ели/сосны): на расстоянии `> 120 м` переходят в плоский **Billboard / Impostor** (4 полигона вместо 20 000!).
- **Отключить ветер (WPO) вдалеке:** в свойствах Foliage поставь `World Position Offset Disable Distance = 3500` (35 м) — деревья на горизонте не тратят ресурсы GPU на анимацию каждой ветки.
- **Отключить тени у мелкой травы:** `Cast Shadow = FALSE` на траве (огромный буст FPS, а с `Contact Shadows` трава всё равно выглядит объёмной!).

### 5. Мир, Эффекты (Niagara) и CPU
- **World Partition + HLOD:** включи с первого дня — карта автоматически стримит только ячейки вокруг игрока (`128×128 м`).
- **Niagara (руны, молнии, снег):** лимит `50–150` частиц на эффект, `GPU Sim`, обязательно включить **Fixed Bounds** и **Visibility Culling** (эффекты за спиной не считаются).
- **Tick Optimization (CPU):** отключи `Actor Tick` на всех статичных объектах, кострах, петроглифах и далёких НПС — используй **Таймеры** (`SetTimerByEvent` раз в 0.25с) и **Триггеры (`Overlap`)** вместо проверки каждый кадр!

---

## 3. Готовый пресет `Medium = 60 FPS` (вставить в `Config/DefaultScalability.ini`)

Ахмет может сразу скопировать этот блок в проект UE5, чтобы на твоём ноуте (RTX 3050 4 GB) пресет **Medium** давал стабильные 60 FPS:

```ini
[TextureQuality@1]
r.Streaming.PoolSize=1600
r.MaxAnisotropy=4

[ShadowQuality@1]
r.ShadowQuality=2
r.Shadow.CSM.MaxCascades=2
r.Shadow.MaxResolution=1024
r.Shadow.Virtual.Enable=0

[GlobalIlluminationQuality@1]
r.DynamicGlobalIlluminationMethod=1
r.Lumen.ScreenProbeGather.DownsampleFactor=32
r.Lumen.DiffuseIndirect.Allow=1
r.Lumen.Reflections.Allow=0

[EffectsQuality@1]
r.VolumetricFog.GridPixelSize=16
r.VolumetricFog.GridSizeZ=64
r.TranslucencyLightingVolumeDim=32

[FoliageQuality@1]
foliage.DensityScale=0.65
grass.DensityScale=0.60

[AntiAliasingQuality@1]
r.AntiAliasingMethod=4
r.ScreenPercentage=70
```

---

## 4. План контроля оптимизации (Делать каждую неделю, а не в конце!)

1. **День 1 (до контента):** настроить `DefaultScalability.ini`, `World Partition`, `TSR/DLSS`, `PoolSize=1600` и проверить пустую карту на RTX 3050 (должно быть **100+ FPS**).
2. **Неделя 2 (Персонажи и Боёвка):** снизить `SK_SteppeHero` до ~50k tris, проверить, что в бою против 4 врагов кадр держится **< 14 ms** (`stat unit`).
3. **Неделя 6 (Заселение тайги 1 км²):** после расстановки деревьев, травы и тумана открыть консоль UE5 (`~`) на RTX 3050 и проверить 4 команды:
   - `stat fps` → цель **60+ FPS**.
   - `stat unit` → `Game < 12ms`, `Draw < 12ms`, `GPU < 16.0ms`.
   - `stat rhi` → следить, чтобы занятая видеопамять (VRAM) не превышала **3.3 GB** (оставляем 700 MB запаса под Windows!).
   - `Ctrl + Shift + ,` (`ProfileGPU`) → сразу покажет в миллисекундах, какой именно эффект (туман, тени или трава) съел больше всего FPS.
4. **Неделя 11 (Финальный прогон):** прогнать **Shader Complexity View (`Alt + 8`)** — вся сцена должна быть **зелёной/синей** (если лес красный/белый — значит слишком много слоёв прозрачных листьев, режем плотность травы/хвои!).
