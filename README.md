# MODELS_GAME

UE5-ready 3D assets repository for the Kazakh Game project (weapons & characters), built in **Blender 5.2** + **Hunyuan3D-2** sculpted characters.

## Renders

### Wrath of Tengri (Тәңірдің қаһары)
![Wrath of Tengri](renders/wrath_of_tengri_preview.png)

### Weapons Arsenal
![Weapons Arsenal](renders/weapons_arsenal_preview.png)

### Weapons Extras & Upgraded Shield (Scabbards, Runic Wrap, Ornamental Shield)
![Weapons Extras](renders/weapons_extras_preview.png)

### Sculpted Characters (Hunyuan3D-2 -> Blender 5.2 PBR + UE5 Rig)
![Characters](renders/characters_preview.png)

## Exported UE5 Assets (`exports/`)

All `.fbx` files are exported with **UE5 conventions**: `1 Blender meter = 100 UE5 cm`, Z-up, `-Y` forward, Face smoothing, embedded materials, and clean gameplay pivots (grip center for weapons, feet at `Z = 0` for characters). Each asset also includes a `.glb` copy.

| Asset | UE5 FBX | GLB | Source `.blend` | Notes |
|---|---|---|---|---|
| **Wrath of Tengri (Тәңірдің қаһары)** | `exports/SM_WrathOfTengri.fbx` | `exports/SM_WrathOfTengri.glb` | `weapons/wrath_of_tengri.blend` | Flanged war-mace, cracked glowing core, Darkkhan tamga, Orkhon runes, crimson banner |
| **Steppe Saber (Қылыш)** | `exports/SM_SteppeSaber.fbx` | `exports/SM_SteppeSaber.glb` | `weapons/weapons_arsenal.blend` | Curved single-edged blade, forged guard, leather grip |
| **Steppe Saber Scabbard** | `exports/SM_SteppeSaberScabbard.fbx` | `exports/SM_SteppeSaberScabbard.glb` | `weapons/weapons_extras.blend` | Curved leather scabbard with steel locket, suspension rings & chape |
| **Steppe Spear (Найза)** | `exports/SM_SteppeSpear.fbx` | `exports/SM_SteppeSpear.glb` | `weapons/weapons_arsenal.blend` | 2.1m spear with leaf blade & horsehair tuft (`шашақ`) |
| **Steppe Shield (Қалқан)** | `exports/SM_SteppeShield.fbx` | `exports/SM_SteppeShield.glb` | `weapons/weapons_extras.blend` | 68cm domed leather shield with steel boss, rim, rivets & raised steppe ornaments |
| **Steppe Dagger (Қанжар)** | `exports/SM_SteppeDagger.fbx` | `exports/SM_SteppeDagger.glb` | `weapons/weapons_arsenal.blend` | Compact double-edged dagger |
| **Steppe Dagger Sheath** | `exports/SM_SteppeDaggerSheath.fbx` | `exports/SM_SteppeDaggerSheath.glb` | `weapons/weapons_extras.blend` | Tapered leather sheath with iron bands & steel tip |
| **Steppe Recurve Bow (Садақ)** | `exports/SM_SteppeBow.fbx` | `exports/SM_SteppeBow.glb` | `weapons/weapons_arsenal.blend` | Composite horsebow with string |
| **Steppe Arrow** | `exports/SM_SteppeArrow.fbx` | `exports/SM_SteppeArrow.glb` | `weapons/weapons_arsenal.blend` | Standalone projectile mesh |
| **Steppe Quiver** | `exports/SM_SteppeQuiver.fbx` | `exports/SM_SteppeQuiver.glb` | `weapons/weapons_arsenal.blend` | Fur-trimmed leather quiver |
| **Runic Cloth Wrap** | `exports/SM_RunicClothWrap.fbx` | `exports/SM_RunicClothWrap.glb` | `weapons/weapons_extras.blend` | Rolled & draped linen wrap with glowing Orkhon Turkic runes |
| **Main Hero (Sculpted + Rig)** | `exports/SK_SteppeHero.fbx` | `exports/SK_SteppeHero.glb` | `characters/steppe_hero.blend` | 1.82m, ~45k tris game-ready sculpt (Hunyuan3D-2 -> Blender PBR + UE5 humanoid rig) |
| **Darkkhan Boss (Sculpted + Rig)** | `exports/SK_DarkkhanBoss.fbx` | `exports/SK_DarkkhanBoss.glb` | `characters/darkkhan_boss.blend` | Base mesh 2.08m, ~50k tris PBR + UE5 rig (UE5 canonical boss height: **3.0m Phase 1 → 4.0m Phase 2**) |

## UI / Interface & UE5 Agent Sync
- **Start here (for UE5 / other agents):** [`AGENT_HANDOFF_LOG.md`](AGENT_HANDOFF_LOG.md) — changelog of deleted/active files and UE5 import instructions.
- **UI Concept Arts & DataTables:** [`interface/`](interface/README.md) (`main_menu/`, `world_map/`, `equipment/`, `hud/`, `pause_and_settings/`).
- **UI/UX Master Plan & Lore Canon:** [`docs/UE5_UI_UX_MASTER_PLAN.md`](docs/UE5_UI_UX_MASTER_PLAN.md) & [`docs/GDD_KazakhSoulslike.md`](docs/GDD_KazakhSoulslike.md).

## UE5 Import Tips
1. Drag any `SM_*.fbx` into UE5 Content Browser -> enable **Combine Meshes** and **Import Materials**.
2. For glowing runes/cracks on `SM_WrathOfTengri` & `SM_RunicClothWrap`, boost Emissive in UE5 Material Editor so Lumen/Bloom picks up the glow.
3. For `SK_SteppeHero.fbx` / `SK_DarkkhanBoss.fbx`, import as **Skeletal Mesh** (or upload to Mixamo / UE5 IK Rig for instant combat animations).
