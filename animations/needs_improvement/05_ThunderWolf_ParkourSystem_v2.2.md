# ThunderWolf — Parkour System v2.2.0 (`needs_improvement`)

- **Источник:** [YouTube — Unreal Engine Parkour System v2.2.0 Update! | ThunderWolf](https://youtu.be/XceElLFdKiw)
- **Автор:** **ThunderWolf** (Patreon / демо-файлы; нативная интеграция с **GASP**!)
- **Главные фишки v2.2.0:** полная связка с **GASP Motion Matching**, **Precision Jumping**, **Beam Mechanics** (лазание по балкам), **Motion Warping** на уступы и **Tic-Tac Climb/Vault**.
- **Куда в QAZAQGAME:** Вертикальное исследование **башен Мұнара**, **крыш Сгоревшего Керуен-Сарая**, **руин Таңбалы** и **дома в священном дереве «Бәйтерек»**.

## Что ОСТАВЛЯЕМ и КАК УЛУЧШИТЬ под стиль QAZAQGAME
| Механика | Статус | Что доработать под тяжёлый соулслайк |
|---|---|---|
| **GASP Integration + Warp Rotation** | Оставить | Отлично стыкуется с нашей базой движения из `ready_to_use/01_GASP_MotionMatching_Locomotion.md` |
| **Precision Jumping & Ledge Climb** | Доработать | Снизить скорость карабканья (`Play Rate = 0.80–0.85x`) и добавить трату **стамины** — ощущается тяжелее и реалистичнее для воина в шкурах и с оружием |
| **Beam Mechanics (Балки/Перекрытия)** | Доработать | Идеально для канатных мостов и ветвей **«Бәйтерек-убежища»** и обрушенных балок в советских заброшках |

## Что УДАЛЯЕМ (прям не подходит)
- ❌ **Tic-Tac Climb & Tic-Tac Vault (акробатические отталкивания от стен)** — стиль *Mirror's Edge / Assassin's Creed* выглядит неуместно для сурового степного воина в кожаном чапане и с тяжёлым оружием за спиной.
