# QwertNikol — Counter & Finisher Animations (`needs_improvement`)

- **Источник:** [YouTube — Counter & Finisher Animations | UE4 Marketplace | Preview | QwertNikol](https://youtu.be/WlhW3OSu810)
- **Автор:** **QwertNikol** (Fab / UE Marketplace)
- **Объём:** **60 ручных Root Motion анимаций** (60 FPS, IK-кости, фиксированная дистанция между бойцами ~`156 UE units`):
  - **15 Counter-Attacks** + **15 Reaction Counter-Attacks**
  - **10 Finishers** + **10 Reaction Finishers**
  - **5 Throw Finishers** + **5 Reaction Throw Finishers**
- **Скелет:** **UE4 Skeleton** (нужен ретаргет на UE5 `SK_Mannequin` / `SK_SteppeHero`)
- **Куда в QAZAQGAME:** Парные контратаки и жестокие добивания для **Рунических бинтов** (немой **Wolf / Қасқыр**) против людей-врагов (**Нөкеры / Разведчики DARK-KHAN**).

## Что ОСТАВЛЯЕМ и КАК УЛУЧШИТЬ под стиль QAZAQGAME
| Категория | Статус | Что доработать в UE5 |
|---|---|---|
| **15 Counter-Attacks + 15 Reactions** | Доработать | **IK Retarget** с UE4 на UE5 `SK_Mannequin`; использовать **Motion Warping** для идеального выравнивания дистанции `156 units` перед стартом пары; добавить **синий импульс рун `Жел/Найзағай`** и `Hitstop 0.06–0.08s` |
| **10 Finishers + 10 Reactions** | Доработать | Ограничить **только на гуманоидов-людей** (Нөкеры, бандиты, Барлаушы); убрать современный «уличный» оттенок за счёт чуть более тяжёлого `Play Rate = 0.90–0.95` и тёмного **MetaSounds** баса + `CameraShake` |

## Что УДАЛЯЕМ (прям не подходит)
- ❌ **5 Throw Finishers + 5 Reactions** — броски/захваты в стиле рестлинга и уличных драк нелепо смотрятся против закованных в ламеллярную броню **Қара-Батыров**, каменных **Балбал-тасов** и 3.6-метрового **DARK-KHAN**.
- ⚠️ **Ограничение по целям:** парные добивания из этого пака **не использовать** против зверей (*Қар барысы*, волки), големов и великанов (*Дәу*).
