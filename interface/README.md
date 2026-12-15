# QAZAQGAME («Дала жады») — Interface (`interface/`)

Единая папка всех ассетов, концепт-артов и UE5 DataTables для пользовательского интерфейса игры (**UE5 CommonUI** + **Enhanced Input** + **String Tables `KZ / RU / EN`**).

Полная архитектурная спецификация: [`docs/UE5_UI_UX_MASTER_PLAN.md`](../docs/UE5_UI_UX_MASTER_PLAN.md).

## Структура папок

| Папка | Назначение | Содержимое |
|---|---|---|
| [`main_menu/`](main_menu/) | **Главное меню** (*The Witcher 3* style, `Lvl_MainMenu`) | `main_menu_concept.jpg`, `DT_MainMenuThemes.csv` |
| [`world_map/`](world_map/) | **Карта мира** (*Elden Ring* circular top-down style) | `world_map_dala_zhady.jpg`, `DT_MapMarkers.csv` |
| [`equipment/`](equipment/) | **Меню экипировки** (*God of War* style: ГГ + Көк бөрі) | `equipment_menu_concept.jpg`, `DT_ArmorHero.csv`, `DT_WolfGear.csv` |
| [`hud/`](hud/) | **Игровой HUD** (HP / Рух / Төзім, Көк бөрі, крестовина, босс-бар) | `README.md` (спецификация виджетов) |
| [`pause_and_settings/`](pause_and_settings/) | **Пауза, настройки графики и субтитры (`KZ / RU / EN`)** | `README.md` (ссылка на `docs/UE5_GRAPHICS_SETTINGS_SPEC.md`) |
| [`icons_and_ornaments/`](icons_and_ornaments/) | **Иконки, рамки редкости и казахский орнамент** (*қошқар мүйіз*) | Плейсхолдер под 2D-иконки (`PNG/SVG`) |
