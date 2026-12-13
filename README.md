# MODELS_GAME

UE5-ready 3D assets repository for the Kazakh Game project (weapons & characters), built in **Blender 5.2**.

## Renders

### Wrath of Tengri (Тәңірдің қаһары)
![Wrath of Tengri](renders/wrath_of_tengri_preview.png)

### Weapons Arsenal
![Weapons Arsenal](renders/weapons_arsenal_preview.png)

### Characters (UE5 Blockout + Rig Base)
![Characters](renders/characters_preview.png)

## Exported UE5 Assets (`exports/`)

All `.fbx` files are exported with **UE5 conventions**: `1 Blender meter = 100 UE5 cm`, Z-up, `-Y` forward, Face smoothing, embedded materials, and clean gameplay pivots (grip center for weapons, feet at `Z = 0` for characters). Each asset also includes a `.glb` copy.

| Asset | UE5 FBX | GLB | Source `.blend` | Notes |
|---|---|---|---|---|
| **Wrath of Tengri (Тәңірдің қаһары)** | `exports/SM_WrathOfTengri.fbx` | `exports/SM_WrathOfTengri.glb` | `weapons/wrath_of_tengri.blend` | Flanged war-mace, glowing Darkkhan tamga & Orkhon collar runes, crimson banner |
| **Steppe Saber (Қылыш)** | `exports/SM_SteppeSaber.fbx` | `exports/SM_SteppeSaber.glb` | `weapons/weapons_arsenal.blend` | Curved single-edged blade, forged guard, leather grip |
| **Steppe Spear (Найза)** | `exports/SM_SteppeSpear.fbx` | `exports/SM_SteppeSpear.glb` | `weapons/weapons_arsenal.blend` | 2.1m spear with leaf blade & horsehair tuft (`шашақ`) |
| **Steppe Shield (Қалқан)** | `exports/SM_SteppeShield.fbx` | `exports/SM_SteppeShield.glb` | `weapons/weapons_arsenal.blend` | 68cm domed leather shield with steel boss, rim & rivets |
| **Steppe Dagger (Қанжар)** | `exports/SM_SteppeDagger.fbx` | `exports/SM_SteppeDagger.glb` | `weapons/weapons_arsenal.blend` | Compact double-edged dagger |
| **Steppe Recurve Bow (Садақ)** | `exports/SM_SteppeBow.fbx` | `exports/SM_SteppeBow.glb` | `weapons/weapons_arsenal.blend` | Composite horsebow with string |
| **Steppe Arrow** | `exports/SM_SteppeArrow.fbx` | `exports/SM_SteppeArrow.glb` | `weapons/weapons_arsenal.blend` | Standalone projectile mesh |
| **Steppe Quiver** | `exports/SM_SteppeQuiver.fbx` | `exports/SM_SteppeQuiver.glb` | `weapons/weapons_arsenal.blend` | Fur-trimmed leather quiver |
| **Main Hero (Blockout + Rig)** | `exports/SK_SteppeHero.fbx` | `exports/SK_SteppeHero.glb` | `characters/steppe_hero.blend` | 1.82m A-pose base mesh + humanoid skeleton (ready for UE5 prototyping / upgrade via Image-to-3D) |
| **Darkkhan Boss (Blockout + Rig)** | `exports/SK_DarkkhanBoss.fbx` | `exports/SK_DarkkhanBoss.glb` | `characters/darkkhan_boss.blend` | 2.08m A-pose base mesh + humanoid skeleton (ready for UE5 prototyping / upgrade via Image-to-3D) |

## UE5 Import Tips
1. Drag any `SM_*.fbx` into UE5 Content Browser -> enable **Combine Meshes** (if you want one Static Mesh per weapon) and **Import Materials**.
2. For glowing runes/cracks on `SM_WrathOfTengri`, connect an Emissive multiplier (`8.0–15.0`) to `M_TengriGlowCyan` / `M_CrackedTengriIron` in UE5 Material Editor so Bloom lights up.
3. For `SK_SteppeHero.fbx` / `SK_DarkkhanBoss.fbx`, import with **Skeletal Mesh** checked (or retarget via IK Rig to UE5 Mannequin).

## Rebuilding Locally
All models are generated via reproducible Blender 5.2 Python scripts in `scripts/`:
```powershell
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P scripts\build_wrath_of_tengri.py
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P scripts\build_weapons_arsenal.py
& "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b -P scripts\build_characters.py
```
