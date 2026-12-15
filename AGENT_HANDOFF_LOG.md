# AGENT HANDOFF LOG — DALA ZHADY (QAZAQGAME)

> **Для друга (Ахмета) и UE5-агента:** этот файл — главный журнал синхронизации репозитория `kokkanisstr-tech/MODELS_GAME`.  
> Всегда начинайте работу в Unreal Engine 5 с чтения этого файла: здесь указано, что **актуально**, что **удалено**, и где лежат **финальные референсы и DataTables**.

---

## Актуальный канон (обязательно для UE5)

- **DARK-KHAN (Дархан) — масштаб в UE5:**
  - Базовый меш `exports/SK_DarkkhanBoss.fbx` = `2.08 м`.
  - **1-я фаза босса:** **3,0 м** (ставить Actor Scale в UE5 ≈ `1.44` от базового меша / `1.67` от 1.8м манекена).
  - **2-я фаза босса (пробуждение 4 Рухов):** **4,0 м** (плавное увеличение Actor Scale ≈ `1.92` от базового меша / `2.22` от 1.8м манекена).
- **Напарник ГГ:**
  - **1 постоянный физический волк — Көк бөрі** (имеет свою экипировку: броня, ошейник-тұмар, клыки/когти, руна духа — как Атрей в *God of War*).
  - **Навык «Үйір Рухы» (Дух Стаи / Spirit Pack):** активная GAS-способность, призывающая 2–4 духовных волков на 12–18 секунд.
- **4 Руха и локации:**
  - **Дала** → Жетісу (*Tamgaly Petroglyph Canyon / Bayterek*)
  - **Жорық** → Ақ-Дала (*Aidahar Mazar / Burned Keruen-Sarai*)
  - **Тәңір** → Мұз-Тау (*Frozen Sky Temple / Qar Barysy Summit*, размер региона `~3.6 км²`, перепад высот `0 → 750 м`)
  - **Билік** → Күл-Дала (*Dala Zhady Rift → Dark-Khan Citadel*)
- **2 финала:** «Қанды кек» (месть) и «Дала жадының жаңғыруы» (восстановление 4 Рухов, Бедел ≥ 70%).

---

## Что актуально в репозитории (куда смотреть UE5-агенту)

### 1. Интерфейс (`interface/`) — всё для UE5 CommonUI
| Папка | Файлы | Как использовать в UE5 |
|---|---|---|
| `interface/main_menu/` | `main_menu_concept.jpg`<br>`DT_MainMenuThemes.csv` | Собрать `Lvl_MainMenu` + `WBP_MainMenu` (*The Witcher 3* style): левая панель с лого **DALA ZHADY**, справа 3D-сцена в лесу Жетісу (ГГ у Ошақа + спящий Көк бөрі). Импортировать `DT_MainMenuThemes.csv` как DataTable. |
| `interface/world_map/` | `world_map_dala_zhady.jpg`<br>`DT_MapMarkers.csv` | **ЕДИНСТВЕННАЯ актуальная карта** (*Elden Ring* circular top-down style). Использовать как базовую текстуру в `WBP_WorldMap` + Fog of War RenderTarget + импорт `DT_MapMarkers.csv` для Ошақов/Fast Travel. |
| `interface/equipment/` | `equipment_menu_concept.jpg`<br>`DT_ArmorHero.csv`<br>`DT_WolfGear.csv` | Собрать `WBP_MenuShell` + `WBP_EquipmentScreen` (*God of War* style) + `BP_EquipmentPreviewStage` (`SceneCapture2D` для ГГ и Көк бөрі рядом). Импортировать оба CSV как DataTables. |
| `interface/hud/` | `README.md` | Спецификация `WBP_InGameHUD` (HP/Рух/Төзім, Көк бөрі, крестовина, компас, босс-бар). |
| `interface/pause_and_settings/` | `README.md` | Пауза, настройки графики (`docs/UE5_GRAPHICS_SETTINGS_SPEC.md`) и субтитры (`KZ / RU / EN`). |
| `interface/icons_and_ornaments/` | `.gitkeep` | Папка под будущие 2D-иконки, рамки редкости и орнаменты. |

### 2. Реалистичные арт-референсы (`references/`) — ТОЛЬКО реализм UE5
- `references/01_darkkhan_boss.jpg` — DARK-KHAN (реалистичный концепт босса)
- `references/02_weapons_arsenal.jpg` — реалистичный арсенал оружия
- `references/03_hero_turnaround.jpg` — реалистичный turnaround ГГ
- `references/04_wrath_of_tengri_mace.jpg` — реалистичная булава «Тәңірдің қаһары»
- `references/06_bestiary_ue5_realistic.jpg` — реалистичные Жезтырнақ, Мыстан, Балбал-тас, Дәу
- `references/07_locations_dala_zhady_ue5_realistic.jpg` — реалистичные лагерь нөкеров, каньон Таңбалы, советская вышка
- `references/08_taiga_ruins_ue5_realistic.jpg` — реалистичные руины тайги Жетісу

#### Исторические референсы брони и доспехов (`references/historical_armor/`)
> **Важно для UE5:** это исторические референсы **форм, силуэтов, ламеллярных пластин, шлемов и масок-личин**. Финальные 3D-ассеты и текстуры в UE5 делать строго в **реалистичном PBR-стиле** (в едином ключе с `references/01_`–`08_`), подробности в [`references/historical_armor/README.md`](references/historical_armor/README.md).
- `references/historical_armor/01_turkic_khaganate_armor_552_745.jpg` — доспех Тюркского каганата (552–745) и знамя волка
- `references/historical_armor/02_golden_horde_warrior_armor_1224_1459.jpg` — тяжёлый доспех воина Золотой Орды (1224–1459) для Қара-Батыра / `ARM_Chest_QaraBatyr`
- `references/historical_armor/03_kazakh_khanate_warrior_armor_1598_1847.jpg` — доспех воина Казахского ханства (1598–1847) с казахским орнаментом
- `references/historical_armor/04_kipchak_war_mask_helmet_museum.jpg` — музейный фотореференс кыпчакского шлема с маской-личиной (для DARK-KHAN и `ARM_Head_KipchakHelm`)
- `references/historical_armor/05_golden_horde_warriors_painting.jpg` — строй воинов Золотой Орды, щиты и знамёна для лагерей нөкеров
- `references/historical_armor/06_kipchak_masked_warrior_spear_saber.jpg` — кыпчакский воин в маске с копьём (`шашақ`) и саблей

### 3. Документация (`docs/`)
- `docs/UE5_UI_UX_MASTER_PLAN.md` — главный план интерфейса + решённый лор-канон.
- `docs/GDD_KazakhSoulslike.md` — общий GDD (синхронизирован с новым каноном).
- `docs/UE5_GRAPHICS_SETTINGS_SPEC.md`, `docs/UE5_OPTIMIZATION_PLAN.md`, `docs/UE5_COMBAT_ANIMATIONS_ATMOSPHERE_GUIDE.md`.

---

## Журнал изменений (Changelog)

### [2026-12-15] — Добавлены исторические референсы брони (`references/historical_armor/`)
- **ДОБАВЛЕНО:**
  - Новая папка `references/historical_armor/` с 6 историческими референсами (`01_turkic_khaganate_armor_552_745.jpg` .. `06_kipchak_masked_warrior_spear_saber.jpg`) и описанием `references/historical_armor/README.md`.
- **КАК ИСПОЛЬЗОВАТЬ UE5-АГЕНТУ:**
  - Брать из этих файлов конструкции ламеллярных пластин, шлемов, кыпчакских масок-личин (`04_`, `06_`), поножей, наручей и орнаментов для брони ГГ (`interface/equipment/DT_ArmorHero.csv`), DARK-KHAN и нөкеров — с обязательной реализацией материалов в **реалистичном UE5 PBR**.
- **СОХРАНЕНО:**
  - Все 7 основных реалистичных UE5-референсов в корне `references/` (`01_`–`08_`) не тронуты.

### [2026-12-15] — Очистка старых референсов, новая структура `interface/` и финализация канона
- **УДАЛЕНО:**
  - Старая мультяшная/цветная карта `references/05_world_map_dala_zhady.jpg` (полностью заменена круговой картой в стиле *Elden Ring*).
  - Стилизованный лист `references/09_regional_npcs_golems_dau_ue5_realistic.jpg` (не соответствовал реалистичному стилю UE5).
  - Временная папка `data/` (все CSV перенесены внутрь соответствующих папок `interface/`).
- **ДОБАВЛЕНО:**
  - Папка `interface/` со структурой `main_menu/`, `world_map/`, `equipment/`, `hud/`, `pause_and_settings/`, `icons_and_ornaments/`.
  - 3 реалистичных концепт-арта UI: `main_menu_concept.jpg`, `world_map_dala_zhady.jpg`, `equipment_menu_concept.jpg`.
  - 4 готовых UE5 DataTables: `DT_MainMenuThemes.csv`, `DT_MapMarkers.csv`, `DT_ArmorHero.csv`, `DT_WolfGear.csv`.
  - `docs/UE5_UI_UX_MASTER_PLAN.md` и этот файл `AGENT_HANDOFF_LOG.md`.
- **ОБНОВЛЕНО:**
  - `docs/GDD_KazakhSoulslike.md` и `README.md` — синхронизированы рост DARK-KHAN (`3.0 м → 4.0 м`) и система Көк бөрі + «Үйір Рухы».
