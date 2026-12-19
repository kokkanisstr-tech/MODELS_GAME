# QAZAQGAME — Курированный каталог анимаций (UE5)

Все 5 YouTube-паков досконально изучены, отфильтрованы под стиль **QAZAQGAME** (тёмное реалистичное степное фэнтези *Elden Ring / Witcher 3 / Sekiro*, **Unreal Engine 5**, немой герой **Wolf / Қасқыр**, 3.6 м **DARK-KHAN**, 8 классов оружия) и разложены по двум папкам:

- **[`ready_to_use/`](./ready_to_use/)** — **подходят сразу** (реалистичный вес, mocap/ручная работа AAA-уровня, честный Root Motion, совместимость с `SK_Mannequin` и Motion Matching).
- **[`needs_improvement/`](./needs_improvement/)** — **отличная база, но нужно доработать** (скорость/вес замаха `Play Rate`, убрать лишнюю «акробатику», адаптировать под кривую саблю **Қылыш**, двуручник **Алдаспан**, булаву **«Тәңірдің қаһары»** и **Рунические бинты**).
- **[`UE5_Animation_Mapping.csv`](./UE5_Animation_Mapping.csv)** — сводная таблица всех отобранных и отсеянных анимаций для трекинга и импорта в UE5.

---

## Сравнение 5 изученных паков

| # | Пак (YouTube) | Автор | Кол-во / Тип | Цена / Доступ | Вердикт для QAZAQGAME |
|---|---|---|---|---|---|
| 1 | [Game Animation Sample Project (GASP)](https://youtu.be/4ag7fSlEeKA) | **Unreal Engine (Epic Games)** | **500+** mocap, Motion Matching / Pose Search | **Бесплатно** (Fab) | **`ready_to_use`** — основа передвижения Волка и всех гуманоидов |
| 2 | [Sword & Shield Animation Pack v1.1](https://youtube.com/shorts/y_c_8L2w-LI) | **DOGUN \| MotionForge** | **320** (160 RM + 160 IP), UE 5.4–5.9, `AnimNotifies` | Платный (Fab) | **`ready_to_use`** — лучший под **Қылыш + Қалқан** и **Нөкеров** |
| 3 | [Longsword Vol.2 (Knight Sword Combat)](https://youtu.be/XIXIkKAxm-A) | **MoCap Central** | **423** mocap, 30 FPS, HEMA Ox/Side Guard, `weapon_r` | Платный (Fab) | **`ready_to_use`** (база) + **`needs_improvement`** (мелкие адаптации) |
| 4 | [Great Sword Animation Pack](https://youtu.be/p2goT6jGm4M) | **9CG** | 60 FPS, RM + IP, тяжёлый двуручник, IK bones | Платный (Fab) | **`needs_improvement`** — переработать под **Алдаспан** и **DARK-KHAN** |
| 5 | [Fighter Animation Pack](https://youtu.be/ncrV-_MIkpU) | **9CG** | 60 FPS, RM + IP, рукопашка + 8-way движение | Платный (Fab) | **`needs_improvement`** — крутая база под **Рунические бинты** Волка |
| 6 | [Parry attacks showcase](https://youtube.com/shorts/VfYw1BFONx0) | **BaconGameDev** | Девлог / референс системы парирования | Бесплатно (видео-референс) | **`ready_to_use`** — эталон тайминга **Parry → Stagger → Counter** |
| 7 | [Advanced Punch Combat System](https://youtu.be/vbvD0kuSCDs) | **LocoDev** | Пошаговый UE5 Blueprint туториал + Motion Warping | Бесплатно (туториал) | **`ready_to_use`** — основа **Motion Warping**, `SphereTrace` и комбо бинтов |
| 8 | [Counter & Finisher Animations](https://youtu.be/WlhW3OSu810) | **QwertNikol** | **60** (15 Counter + 10 Finisher + 5 Throw + реакции), UE4, 60 FPS | Платный (Fab) | **`needs_improvement`** — ретаргет UE4→UE5, оставить Counter/Finisher, убрать Throw |
| 9 | [Stealth Takedown UE5](https://youtu.be/enpVbbRRow4) | **Gorka Games** | Пошаговый Blueprint-гайд (Motion Warping + парные монтажи) | Бесплатно (туториал) | **`ready_to_use`** — основа скрытных убийств **Қанжарлар** в лагерях нөкеров |
| 10 | [Parkour System v2.2.0](https://youtu.be/XceElLFdKiw) | **ThunderWolf** | GASP-интеграция, Precision Jump, Beams, Warp Rotation | Платный (Patreon) | **`needs_improvement`** — оставить балки/уступы под руины, убрать *Tic-Tac* |
| 11 | [Smart Stealth System](https://youtu.be/s_qX-nedA3E) | **Outlaw's Vengeance** | Девлог / архитектура стелс-AI в UE5 | Бесплатно (видео-референс) | **`ready_to_use`** — умные часовые, реакция на тела, уход от погони |
| 12 | [Assassin/BackStab System UE5](https://youtu.be/syd8_y7n-C0) | **Unreal University** | UE5 Blueprint Interface (`bp_backstab`) + Enhanced Input | Бесплатно (туториал) | **`ready_to_use`** — чистая архитектура `CanBackstab` / `PerformBackstab` |
| 13 | [ALS v4 Stealth Kill (UE4)](https://youtu.be/lkZN-CKBuNE) | **AtomicShow** | Устаревший прототип UE4 под **ALS v4** | Видео-превью | **`removed`** — устаревший ALS v4; полностью заменён связкой **GASP + Gorka + Unreal Univ.** |
| 14 | [Parkour System That Doesn't Suck](https://youtu.be/E9Znu_P7vJQ) | **Outlaw's Vengeance** | Девлог / плавность переходов и динамическая камера | Бесплатно (видео-референс) | **`needs_improvement`** — забираем плавные *vault*-переходы и камеру, убираем *wall-runs* |

---

## Что мы ПОЛНОСТЬЮ УБРАЛИ (не подходит под стиль QAZAQGAME)

Эти анимации вырезаются сразу при интеграции в UE5 — они ломают атмосферу тяжёлого реалистичного соулслайка:

- ❌ **Double Jump** (*9CG Fighter*) — аркадный платформер, не вписывается в физику Волка.
- ❌ **Air Dodge 4-ways** (*9CG Fighter*) — «воздушные рывки» ломают читаемость боёвки *Elden Ring / Sekiro*.
- ❌ **Aerial / Air-to-Floor / Upward Launch Juggling** (*9CG Great Sword* и *9CG Fighter*) — стиль аниме/DMC, конфликтует с тяжёлым степным оружием.
- ❌ **Чрезмерные Tornado-крутилки** (*9CG Great Sword*) — нереалистичны для обычного боя (оставляем только как переработанную редкую спец-атаку `Weapon Art` / фазу босса).
- ❌ **Дублирующиеся In-Place циклы обычной ходьбы/бега** (*9CG Great Sword* / *9CG Fighter*) — полностью заменяются более живым **GASP Motion Matching**.
- ❌ **5 Throw Finishers + 5 Reactions** (*QwertNikol Counter & Finisher*) — уличные/рестлинг-броски выбиваются из тёмного степного фэнтези и не работают против бронированных **Қара-Батыров**, големов и **DARK-KHAN**.
- ❌ **Tic-Tac Climb & Tic-Tac Vault** (*ThunderWolf Parkour v2.2.0*) — акробатические отскоки от стен в духе *Mirror's Edge / Assassin's Creed* не подходят приземлённому степному воину.
- ❌ **UE4 ALS v4 Stealth Kill** (*AtomicShow*) — устаревшая база **UE4 ALS v4**; мы используем современный **UE5 GASP Motion Matching** + **`bp_backstab`** + **Motion Warping**, тянуть старую архитектуру оверлеев ALS смысла нет.
- ❌ **Wall-Runs** (*Outlaw's Vengeance Parkour*) — бег по стенам не вписывается в тяжёлую физику QAZAQGAME.

> **Важно про GitHub:** мы не можем и не имеем права выкладывать на GitHub пиратские `.fbx`/`.uasset` платных паков с Fab — в этих папках лежат готовые **технические спеки, отфильтрованные списки клипов, настройки улучшения (`Play Rate`, `Hitstop`, `AnimNotify`, `IK Retarget`) и ссылки на официальные источники**. После покупки/скачивания паков с Fab (GASP бесплатный!) просто мигрируй нужные папки в UE5 и отметь галочки в [`UE5_Animation_Mapping.csv`](./UE5_Animation_Mapping.csv).

---

## Как подключать всё это в UE5 (под `SK_SteppeHero` и `SK_DarkkhanBoss`)
1. Создайте проект UE5 на базе бесплатного **GASP** (Motion Matching уже работает из коробки).
2. Подключите **IK Rig & IK Retargeter** (цепочки: `Spine`, `LeftArm`, `RightArm`, `LeftLeg`, `RightLeg`, `Root`).
3. На всех боевых `AnimMontage` включите **Enable Root Motion** + добавьте `AnimNotifyState` для **Input Buffer (0.2s)**, **Weapon Trail (Niagara)** и **Hitstop (`0.04–0.11s`)**.
4. Для **DARK-KHAN (рост 3.6 м, scale 2.0)** замедлите `Play Rate` на замахах до `0.62–0.72` — тогда каждый удар **«Тәңірдің қаһары»** будет ощущаться по-настоящему колоссальным.
