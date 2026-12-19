# BaconGameDev — UE5 Parry Attacks Showcase (`ready_to_use` — Референс механики)

- **Источник:** [YouTube Shorts — UE5 - Parry attacks showcase | BaconGameDev](https://youtube.com/shorts/VfYw1BFONx0)
- **Автор:** **BaconGameDev** (Tuong Nguyen)
- **Тип:** Девлог / референс **боевой системы** (не готовый пак на Fab, а пример реализации таймингов парирования в UE5)
- **Куда в QAZAQGAME:** Эталон ощущения **Парирования (Parry) → Прерывание / Оглушение (Stagger) → Контратака (Guard Counter / Riposte)** для Волка (**Қалқан**, **Қылыш**, **Алдаспан**).

## Что забираем в архитектуру боёвки UE5
- **Жёсткое окно тайминга (Parry Window):** `AnimNotifyState_ParryWindow` длительностью `0.18–0.24с` (с пассивкой *«Железный Отпор»* +25% → `0.24–0.30с`).
- **Мгновенный Interrupt + Stagger врага:** при попадании удара врага в окно парирования атака обрывается, враг уходит в `HitReact_Parried` и его шкала **Poise** получает мощный рывок.
- **Плавный переход в контратаку:** сразу открывается окно (`0.8с`) для ответного удара с **Hitstop (`0.08с`)**, золотыми искрами (**Niagara**), `CameraShake` и басовым звоном стали (**MetaSounds**).
