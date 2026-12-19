# Unreal University — Assassin / BackStab System UE5 (`ready_to_use` — Туториал)

- **Источник:** [YouTube — How To Make Assassin/BackStab System In Unreal Engine 5 | Unreal University](https://youtu.be/syd8_y7n-C0)
- **Автор:** **Unreal University**
- **Тип:** Бесплатный UE5 Blueprint-гайд (чистая архитектура под **Enhanced Input**)
- **Куда в QAZAQGAME:** Модульная система **BackStab / Riposte** (`x2.5` крит-урон после пробития **Poise** или удар в спину с **Қанжарлар / Қылыш**).

## Что забираем БЕЗ изменений в проект
- **Blueprint Interface (`bp_backstab`):** функции `CanBackstab` и `PerformBackstab` — не нагружают `Actor Tick` и работают с любым типом врага (*Нөкер-Сарбаз, Лучник, Қара-Батыр*).
- **Enhanced Input:** привязка к нашей боевой кнопке (`LMB` / `E`) с приоритетом, когда враг оглушён или повёрнут спиной.
- **Синхронные монтажи:** парная анимация игрока и жертвы с мгновенной блокировкой AI.

## Как объединить с Gorka Games
- Архитектуру интерфейса (`bp_backstab`) берём из **Unreal University**, а **Motion Warping** для идеального выравнивания позиции добавляем из **Gorka Games** (`06_GorkaGames_StealthTakedown.md`).
