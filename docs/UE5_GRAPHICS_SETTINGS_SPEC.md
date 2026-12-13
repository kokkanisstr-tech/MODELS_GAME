# QAZAQGAME — Полная Спецификация Меню Настроек Графики (Low / Medium / High / Epic / Custom)

> Система настроек графики в **Unreal Engine 5**, которая позволяет **любому игроку** свободно переключать пресеты (**Низкие / Средние / Высокие / Ультра / Свои**) и тонко настраивать каждый параметр отдельно, с живым индикатором видеопамяти (VRAM), авто-определением железа и сохранением через `UGameUserSettings`.

---

## 1. Общие Пресеты Качества (Overall Quality Presets)

| Пресет | Целевое железо | Цель FPS (1080p / 1440p) | Ключевые особенности |
|---|---|---|---|
| **Low (Низкие — `@0`)** | GTX 1650 / слабые ноуты (4 GB VRAM) | **60 FPS (1080p)** | Без Lumen GI (только SkyLight), обычный Height Fog, тени 512px, трава 35%, DLSS/TSR Performance |
| **Medium (Средние — `@1`)** | **RTX 3050 Laptop (4 GB VRAM)** | **60 FPS (1080p)** | Облегчённый Software Lumen, Volumetric Fog (`Grid=16`), тени CSM 1024px, трава 65% (`35м`), DLSS/TSR Balanced/Quality |
| **High (Высокие — `@2`)** | **RTX 5060 Laptop (8 GB VRAM)** / RTX 3060+ | **60+ FPS (1440p)** | Полный Software Lumen + Reflections, Virtual Shadow Maps, Volumetric Fog (`Grid=8`), трава 85% (`60м`), DLSS Quality |
| **Epic (Ультра — `@3`)** | RTX 4070+ (12+ GB VRAM) | **60+ FPS (1440p/4K)** | Максимальный Lumen, Ultra VSM, плотная тайга 100% (`90м`), 2K–4K текстуры, Native/DLAA |
| **Custom (Свои)** | Любое | Настраивает игрок | Автоматически активируется, как только игрок меняет любой ползунок вручную |

### Авто-определение при первом запуске игры
При первом старте игры вызывается `UGameUserSettings::RunHardwareBenchmark()` + проверка объёма VRAM:
- `VRAM <= 4.5 GB` → автоматически ставится **Medium** + `PoolSize = 1600 MB` + **DLSS Quality** (или TSR 70%).
- `VRAM <= 8.5 GB` → автоматически ставится **High** + `PoolSize = 3000 MB`.
- `VRAM > 8.5 GB` → **Epic**.

---

## 2. Полная структура меню «Настройки → Графика» (UI/UX в CommonUI)

### Блок A — Экран (Display)
1. **Режим экрана:** Полный экран (*Fullscreen*) / Окно без рамки (*Borderless*, по умолчанию) / Оконный (*Windowed*).
2. **Разрешение:** авто-список доступных разрешений монитора (`1280×720`, `1920×1080`, `2560×1440`, `3840×2160`).
3. **Ограничение FPS:** `30 / 60 / 90 / 120 / Без лимита`.
4. **Вертикальная синхронизация (V-Sync):** Вкл / Выкл.
5. **Поле зрения (FOV):** ползунок `75° – 105°` (по умолчанию `90°`).
6. **Яркость / Гамма:** ползунок с калибровочной иконкой **Тамги Тәңірі** («Настройте так, чтобы левая тамга была едва видна»).

### Блок B — Апскейлинг и Сглаживание (Upscaling & AA)
1. **Технология апскейлинга:**
   - **NVIDIA DLSS** *(показывается автоматически, если у игрока RTX-видеокарта)*
   - **AMD FSR 2/3** *(для карт AMD / GTX)*
   - **UE5 TSR** *(встроенный универсальный апскейлер)*
   - **Выкл (Native)**
2. **Режим качества апскейлинга:** `Ultra Performance (33%) / Performance (50%) / Balanced (58%) / Quality (67%) / DLAA-Native (100%)`.
3. **Резкость (Sharpness):** ползунок `0% – 100%`.
4. **Масштаб рендера (Screen Percentage):** активен при TSR/Native (`50% – 100%`).

### Блок C — Детальные настройки качества (каждая регулируется отдельно!)
| Параметр в меню | Low (`0`) | Medium (`1`) | High (`2`) | Epic (`3`) |
|---|---|---|---|---|
| **Общий пресет** | Низкие | Средние | Высокие | Ультра *(или Свои)* |
| **Качество текстур** | `Pool=1000`, 512–1K | `Pool=1600`, 1K–2K | `Pool=3000`, 2K | `Pool=4500`, 2K–4K |
| **Качество теней** | CSM 512px, 1 каскад | CSM 1024px, 2 каскада | VSM (2048 pages) | VSM Ultra (4096 pages) |
| **Глобальное освещение (Lumen)** | Выкл (SkyLight) | Облегч. Lumen (`Downsample=32`) | Software Lumen | High Software Lumen |
| **Отражения** | Выкл | SSR (Screen Space) | Lumen Reflections | High Lumen Reflections |
| **Объёмный туман тайги** | Обычный Height Fog | Volumetric (`Grid=16`) | Volumetric (`Grid=8`) | Volumetric Ultra (`Grid=4`) |
| **Растительность (Тайга/Трава)** | 35%, дальность `20м`, без теней | 65%, дальность `35м`, без теней | 85%, дальность `60м` | 100%, дальность `90м`, тени |
| **Дальность прорисовки** | `0.6x` | `0.8x` | `1.0x` | `1.3x` |
| **Эффекты (Руны, Молнии, Снег)** | Минимум частиц (30%) | Средне (65%) | Высоко (100%) | Максимум + доп. искры |
| **Постобработка** | Базовая | Стандарт | Высокая | Ультра |

### Блок D — Индивидуальные переключатели (любимые у игроков!)
- **Размытие в движении (Motion Blur):** Вкл / **Выкл** *(по умолчанию ВЫКЛ!)*.
- **Глубина резкости (Depth of Field):** Вкл / Выкл.
- **Свечение рун и огня (Bloom):** Низкое / Среднее / Высокое.
- **Виньетка и зернистость плёнки:** Вкл / Выкл.
- **Счётчик FPS в углу экрана:** Вкл / Выкл *(встроенная удобная функция для тестирования!)*.

---

## 3. Умные UX-мелочи меню настроек

1. **Индикатор видеопамяти (VRAM Meter):** полоска в правом верхнем углу меню настроек: `VRAM: 2.6 / 4.0 GB`. При выборе текстур/теней сразу пересчитывает примерный расход — зелёный (< 75%), жёлтый (75–90%), красный (> 90%, предупреждение о возможных фризах).
2. **Таймер подтверждения (15 секунд):** при смене разрешения или Fullscreen появляется окно *«Сохранить настройки экрана? Авто-откат через 15 сек»* — защита от чёрного экрана.
3. **Кнопки внизу экрана:** `[Применить]` · `[Авто-настройка под ПК]` · `[Сбросить по умолчанию]`.
4. **Живой предпросмотр:** меню полупрозрачное поверх мира игры — игрок меняет качество тумана или травы и **сразу видит результат на фоне**!

---

## 4. Техническая реализация в UE5 (Blueprints / C++ + `DefaultScalability.ini`)

### Как это работает в Blueprints (5 минут настройки!)
Все настройки привязаны к встроенному объекту `UGameUserSettings`:
1. При нажатии на кнопку пресета (например, **Medium = 1**):
   - `Get Game User Settings` → `Set Overall Scalability Level (1)` → `Apply Settings (False)` → `Save Settings`.
2. При изменении отдельного параметра (например, **Тени → High = 2**):
   - `Get Game User Settings` → `Set Shadow Quality (2)` → поменять текст «Общий пресет» на **«Свои (Custom)»** → `Apply Non-Resolution Settings` → `Save Settings`.
3. Все настройки автоматически сохраняются в `%LOCALAPPDATA%/QazaqGame/Saved/Config/Windows/GameUserSettings.ini` и подхватываются при каждом следующем запуске игры.

### Полный готовый `Config/DefaultScalability.ini` (все 4 уровня: `@0` Low → `@3` Epic)

```ini
; ==================== TEXTURES ====================
[TextureQuality@0]
r.Streaming.PoolSize=1000
r.MaxAnisotropy=2

[TextureQuality@1]
r.Streaming.PoolSize=1600
r.MaxAnisotropy=4

[TextureQuality@2]
r.Streaming.PoolSize=3000
r.MaxAnisotropy=8

[TextureQuality@3]
r.Streaming.PoolSize=4500
r.MaxAnisotropy=16

; ==================== SHADOWS ====================
[ShadowQuality@0]
r.ShadowQuality=1
r.Shadow.Virtual.Enable=0
r.Shadow.CSM.MaxCascades=1
r.Shadow.MaxResolution=512

[ShadowQuality@1]
r.ShadowQuality=2
r.Shadow.Virtual.Enable=0
r.Shadow.CSM.MaxCascades=2
r.Shadow.MaxResolution=1024

[ShadowQuality@2]
r.ShadowQuality=3
r.Shadow.Virtual.Enable=1
r.Shadow.Virtual.MaxPhysicalPages=2048

[ShadowQuality@3]
r.ShadowQuality=4
r.Shadow.Virtual.Enable=1
r.Shadow.Virtual.MaxPhysicalPages=4096

; ==================== GLOBAL ILLUMINATION (LUMEN) ====================
[GlobalIlluminationQuality@0]
r.DynamicGlobalIlluminationMethod=0
r.Lumen.DiffuseIndirect.Allow=0

[GlobalIlluminationQuality@1]
r.DynamicGlobalIlluminationMethod=1
r.Lumen.DiffuseIndirect.Allow=1
r.Lumen.ScreenProbeGather.DownsampleFactor=32

[GlobalIlluminationQuality@2]
r.DynamicGlobalIlluminationMethod=1
r.Lumen.DiffuseIndirect.Allow=1
r.Lumen.ScreenProbeGather.DownsampleFactor=16

[GlobalIlluminationQuality@3]
r.DynamicGlobalIlluminationMethod=1
r.Lumen.DiffuseIndirect.Allow=1
r.Lumen.ScreenProbeGather.DownsampleFactor=8

; ==================== REFLECTIONS ====================
[ReflectionQuality@0]
r.ReflectionMethod=0

[ReflectionQuality@1]
r.ReflectionMethod=2
r.Lumen.Reflections.Allow=0

[ReflectionQuality@2]
r.ReflectionMethod=1
r.Lumen.Reflections.Allow=1
r.Lumen.Reflections.DownsampleFactor=2

[ReflectionQuality@3]
r.ReflectionMethod=1
r.Lumen.Reflections.Allow=1
r.Lumen.Reflections.DownsampleFactor=1

; ==================== EFFECTS & VOLUMETRIC FOG ====================
[EffectsQuality@0]
r.VolumetricFog=0
r.TranslucencyLightingVolumeDim=24

[EffectsQuality@1]
r.VolumetricFog=1
r.VolumetricFog.GridPixelSize=16
r.VolumetricFog.GridSizeZ=64
r.TranslucencyLightingVolumeDim=32

[EffectsQuality@2]
r.VolumetricFog=1
r.VolumetricFog.GridPixelSize=8
r.VolumetricFog.GridSizeZ=96
r.TranslucencyLightingVolumeDim=48

[EffectsQuality@3]
r.VolumetricFog=1
r.VolumetricFog.GridPixelSize=4
r.VolumetricFog.GridSizeZ=128
r.TranslucencyLightingVolumeDim=64

; ==================== FOLIAGE (TAIGA & GRASS) ====================
[FoliageQuality@0]
foliage.DensityScale=0.35
grass.DensityScale=0.30

[FoliageQuality@1]
foliage.DensityScale=0.65
grass.DensityScale=0.60

[FoliageQuality@2]
foliage.DensityScale=0.85
grass.DensityScale=0.85

[FoliageQuality@3]
foliage.DensityScale=1.0
grass.DensityScale=1.0
```
