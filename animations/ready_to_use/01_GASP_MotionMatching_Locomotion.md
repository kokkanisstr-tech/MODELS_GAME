# GASP — Motion Matching Locomotion & Traversal (`ready_to_use`)

- **Источник:** [YouTube — Game Animation Sample Project | Unreal Engine](https://youtu.be/4ag7fSlEeKA)
- **Доступ:** **Бесплатно** на Fab (официальный сэмпл Epic Games)
- **Объём:** **500+ AAA mocap-анимаций**
- **Скелет:** Нативный UE5 Mannequin (`SK_Mannequin` / `Manny & Quinn`)
- **Куда в QAZAQGAME:** **Основное передвижение Wolf / Қасқыр**, все гуманоидные НПС и базовая локомоция Нөкеров.

## Что забираем БЕЗ изменений (подходит на 100%)
- **Motion Matching / Pose Search** база (Responsive Starts, Stops, Pivots, Turns, Cuts)
- **Ходьба, лёгкий бег, спринт** (всё с живой инерцией и переносом веса)
- **Прыжки и приземления** (реалистичная высота, без двойных прыжков)
- **Паркур / Traversal** (подтягивание на уступы, перелезание через камни, перепрыгивание поваленных деревьев и руин в тайге Жетісу)
- **Подкаты / скольжение по склонам** (отлично для заснеженных гор **Мұз-Тау**)

## Как усилить под атмосферу QAZAQGAME
- Добавить `Physical Material` звуков шагов (**MetaSounds**): хруст снега, влажная хвоя, камень руин Таңбалы, гравий степи.
- Привязать к **IK Retargeter** на `SK_SteppeHero` (50k tris).
- Поверх локомоции накладывать **Upper Body Layered Blend** для боевой стойки с оружием (особенно в связке с **DOGUN Sword & Shield** и **MoCap Central Longsword Vol.2**).
