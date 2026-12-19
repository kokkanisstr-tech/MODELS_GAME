# LocoDev — Advanced Punch Combat System + Motion Warping (`ready_to_use` — Туториал UE5)

- **Источник:** [YouTube — Advanced Punch Combat System - Tutorial on UE5 | LocoDev](https://youtu.be/vbvD0kuSCDs)
- **Автор:** **LocoDev** (Fabiano Dias)
- **Тип:** Пошаговый UE5 Blueprint-гайд (идеально для **Ахмета** при сборке боёвки и **Рунических бинтов**!)
- **Куда в QAZAQGAME:** Техническая основа для **8-го класса оружия (Рунические бинты / рукопашка Волка)**, а также **Motion Warping**, **Sphere Trace hit detection** и **Lock-On** для всего оружия!

## Что забираем БЕЗ изменений в Blueprints / GAS
- **Motion Warping Component:** динамическое подтягивание и поворот персонажа к цели во время удара — **полностью убирает проблему «ударов мимо воздуха»** в соулслайке!
- **Sphere Trace by Channel + `AnimNotifyState`:** чистая детекция попаданий с разных углов (передние/боковые удары) без громоздких хитбоксов.
- **Ветвящиеся комбо (Multi-Hit Combo Counters):** готовая схема переключения между сериями ударов.
- **Направленные реакции на попадание (по кости попадания)** + базовый AI-бот, шкала HP, блок и Target Lock-On.

## Как связать с остальными паками
- Берите **архитектуру** из LocoDev, а сами движения накладывайте из **9CG Fighter** (`needs_improvement/02_9CG_Fighter_UnarmedAndRunicWraps.md`) и **QwertNikol Counter & Finisher** (`needs_improvement/04_QwertNikol_CounterAndFinisher.md`).
- На каждый удар бинтами повесьте синее свечение орхонских рун и накопление шкалы **Руха**.
