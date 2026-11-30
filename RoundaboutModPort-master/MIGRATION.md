# Roundabout 1.20.1 → 1.21.1 port

**Status: Phase 0 complete (build + mechanical codemods). Not yet compiled.**
The port was done in an environment with no network and no Minecraft/Gradle jars, so nothing here has
been through `javac` against 1.21.1. Everything below was verified only by a JDK 21 *syntax* check
(`0` parse errors across common/fabric/forge) and by reading diffs. Expect a large first batch of
compile errors; Phase 1 is working through them.

## Strategy

Get **common + Fabric** compiling and booting first. Forge is excluded in `settings.gradle` until then
(see "Forge vs NeoForge" below). Fabric is the lower-risk first target: Fabric API is stable, Loom handles
Mojang mappings, and common is compiled into each loader as source.

## What was changed

All code changes are scripted so they can be re-run on top of newer upstream commits:

```
port_tools/run_all.sh <repo-root>      # replays 00, 01, 03, 04, 06-10 on a pristine 1.20.1 tree
python3 port_tools/02_data_migration.py <repo-root>   # data pack migration (run once; moves folders)
python3 port_tools/05_item_predicates.py <repo-root>     # after 02; safe to re-run
```

| Script | What it does | Scale |
|---|---|---|
| `00_misc_fixes.py` | `import x;;` (rejected by JDK 21); moves Gravity's data definition out of `Entity.<init>` into `defineSynchedData` | 1 + 1 files |
| `01_resource_location.py` | `new ResourceLocation(a,b)` → `fromNamespaceAndPath`, `(s)` → `parse` (constructors are private in 1.21) | 3,478 calls / 419 files |
| `02_data_migration.py` | Folder singularisation (`recipes`→`recipe`, `loot_tables`→`loot_table`, `advancements`, `structures`, `tags/blocks→block`, …); recipe/advancement result `item`→`id`; cooking/stonecutting string results → objects; `match_tool` enchantment predicate; `random_chance_with_looting` → `random_chance_with_enchanted_bonus`; `looting_enchant` → `enchanted_count_increase` | 168 JSON files |
| `03_synched_data.py` | `defineSynchedData()` → `(SynchedEntityData.Builder)`; `entityData.define` → `builder.define`; mixin injectors get the builder param; dead `hasItem` guards removed (see note) | 105 overrides + 17 injectors |
| `04_render_color.py` | `renderToBuffer`/`ModelPart.render` 4 float colours → 1 ARGB int; adds `util/ColorUtil` | 197 decls + 484 calls |
| `05_item_predicates.py` | Advancement item predicates `"tag": x` → `"items": "#x"` | 40 JSON files |
| `06_signatures.py` | `appendHoverText` takes `Item.TooltipContext` (+2 mixin handlers); BlockEntity `load`→`loadAdditional`, `saveAdditional`/`getUpdateTag` gain `HolderLookup.Provider`, ItemStack save/parse inside them; 4 call sites. Item NBT and `ContainerSingleItem` not migrated | 20 tooltips / 37 methods |
| `07_effects.py` | `ModEffects` and effect APIs use `Holder<MobEffect>`; custom effects use 1.21.1 method signatures; attribute modifier ids; Hallucination hooks moved | 23 files, run once |
| `08_renames.py` | `hasItem` removed (guards in define methods unwrapped, others become null checks); `setSecondsOnFire` → `igniteForSeconds`; `BlockPathTypes` → `PathType` | 52 guards, 77 checks |
| `09_disc_components.py` | Stand disc, memory disc, stand arrow and Anubis item NBT to typed data components (`item/component/`), registered in Fabric; `isSameItemSameTags` to `isSameItemSameComponents`. Per-Stand state and memory readings stay free-form inside `CustomData`. Forge still needs to register the components | 32 files, 4 new, run once |
| `10_api_renames.py` | `VertexConsumer` builder calls; `hurtAndBreak` takes a slot, old `ItemStack#hurt` moved to `util/ItemDamage`; `Vanishable` removed; `isPathfindable`, `getCloneItemStack`, `playerWillDestroy` signatures; frame timer, dimension type, skin, thrower, `BlockSource`, sneaking speed, model location renames | 204 files, run once |
| `11_item_data.py` | Rest of the item NBT to data components: visage proportions, body bags, energized food, firearms, lighter, stray cat, memory pieces, stored XP, flesh bucket, imbues and others; vanilla components for block state, profile, fireworks, entity and bucket data. Two crossbow/bottle sites remain for their class rewrites | 57 files, 1 new, run once |
| `12_stack_serialization.py` | `ItemStack.of` / `save(new CompoundTag())` to `parseOptional` / `saveOptional` with registry access; inventory save helpers take the registries | 34 files, run once |
| `14_potions_food.py` | `PotionUtils` removed: new `util/PotionUtil` over the potion component, `Potions.X` are `Holder<Potion>`. `Item#isEdible` / `getFoodProperties` removed: new `util/FoodUtil` over the food component, `FoodProperties` accessors renamed, `meat()` removed (flesh block added to `tags/item/meat.json`), builder renames. `Animal#isFood` implemented on Falcon and Snake; Hex's `Item` mixin no longer shadows `isEdible`. Fabric/Forge call sites (`ForgeBrewingRecipes`, `ForgeEatingMixin`, `FabricEnergizedFoodHungerMixin`) not migrated yet | 36 files, 2 new, run once |
| `15_enchantments.py` | Enchantments are data driven: new `util/EnchUtil` (levels by `ResourceKey`, holders, damage/knockback bonus, post-attack effects, loyalty, riptide, channeling, binding curse); `Enchantments.*_ARROWS` renames; Respiration, Aqua Affinity, Depth Strider and blast protection read the `oxygen_bonus`, `submerged_mining_speed`, `water_movement_efficiency` and `explosion_knockback_resistance` attributes; Mending uses `repair_with_xp`; `ZEnchantmentTableBlockEntity` retargeted to `EnchantingTableBlockEntity`; White Album knockback buff hooks `modifyKnockback`; war hammers join `enchantable/sharp_weapon` instead of the `DamageEnchantment` mixin (removed); skeleton arrows carry their weapon; dead `getMobType` mixin removed | 40 files, 1 new mixin rewrite, run once |

**To test in game:** items lost curse of vanishing support with `Vanishable` (needs the `enchantable/vanishing` item tag); the extra held-item models (`ModItemModels`) may need Fabric's model loading plugin; Achtung's arrow renderer mixin still uses the old vertex signature. Also, in 1.21.1, hunger and some other vanilla effects override `applyEffectTick`, so the `MobEffect` mixins (20th Century Boy, Fates hunger) may not reach them. Item NBT will move to **dedicated data components** (decided).

**Note on `hasItem` guards:** in 1.21 `entityData` is still `null` while `defineSynchedData` runs, so the old
`if (!entityData.hasItem(X)) define(X)` guards would NPE during entity construction. They were unwrapped. If you
ever see `Duplicate id value for N` at runtime, two mixins are defining the same accessor.

Build/metadata: Java 21 toolchain/release, Gradle 8.10.2, Loom 1.7, `minecraft_version=1.21.1`, Fabric loader
0.16.5 / API 0.102.0+1.21.1, `pack_format` 8→34, mixin configs `JAVA_21`, `fabric.mod.json` deps.

### Versions to verify (set from memory, could not be checked offline)
- `fabric_version=0.102.0+1.21.1`, `fabric_loader_version=0.16.5`: bump to the latest `+1.21.1` if you like.
- `forge_version=52.0.2` is a **placeholder**; confirm against files.minecraftforge.net before enabling Forge.
- `fabric-loom 1.7-SNAPSHOT` / Gradle 8.10.2: if Gradle complains, use the pair from the current Fabric 1.21.1 example mod.

## Known remaining work (measured on `common/`)

| Area | Size | Notes |
|---|---|---|
| Mixins | 524 classes, 292 vanilla targets, 1,036 `@Inject` | `port_tools/MIXIN_AUDIT.tsv` lists target + injected method names per mixin. `injectors.defaultRequire` is `1`: a missing target is a hard crash. For triage, set it to `0` in the `*.mixins.json` files to boot and read the warnings, then restore it |
| `ItemStack` NBT | 248 uses / 69 files | Removed in 1.20.5 (data components). Stand discs are stored as items, so this is a **design decision** (`CUSTOM_DATA` vs. dedicated components), not a rename. `getOrCreateTag()` is write-through; `CustomData` is not |
| `MobEffect` | 617 uses / 142 files | Effects are `Holder<MobEffect>` now (`addEffect`, `hasEffect`, `removeEffect` signatures) |
| Networking | ~209 uses / 48 files + loader packet code | `CustomPacketPayload` + `StreamCodec` (1.20.5); both loaders' packet classes and the `net.zetalasis.networking` abstraction need reworking |
| `AttributeModifier` | 70 uses | UUID → `ResourceLocation` id |
| `BlockEntity` | 50 uses | `saveAdditional/load` gain `HolderLookup.Provider` (`load` → `loadAdditional`) |
| Items / armor / tiers | ~100 uses | `appendHoverText` takes `Item.TooltipContext`; `ArmorMaterial` and `Tier` reworked |
| Rendering | `RenderSystem` 304 uses, `Tesselator`/`BufferBuilder` 49, `renderBackground` 19 | `BufferBuilder` is begin/`addVertex`/`setColor`-style now; `Screen.renderBackground` signature changed |
| Access widener | 7 lines | `RenderType`/`CompositeState` targets must be re-checked against 1.21.1 names |
| Sodium stub | 1 file | `SodiumChunkBuilderMixin` is an empty `@Pseudo` stub; safe to delete |
| Forge/NeoForge | 67 files | Excluded for now |

## Suggested order

1. `./gradlew :fabric:compileJava` → send/collect the errors, group by category, fix a category at a time (the
   table above is the likely order: effects/holders, NBT, networking, rendering, then the long tail).
2. Boot a dev client with mixin `defaultRequire` temporarily `0`; work down the "failed to apply" warnings.
3. Data/resources load check (`/reload`, advancements, loot, structures).
4. Re-enable a loader for Forge: **decide Forge 52.x vs NeoForge 21.1.x** (NeoForge is where most 1.21.1 mods
   and libraries live; it is a larger rewrite of `forge/`: events, registries, networking, `neoforge.mods.toml`).

## Tooling notes

- `port_tools/javautil.py` is a string/comment/paren-aware helper; the codemods never regex inside literals.
- The syntax gate used here: compile `common+fabric` and `common+forge` with `javac -proc:none` and filter out
  symbol errors, so only parse errors remain. It cannot find type errors; that needs the real build.
- CRLF line endings are preserved in all rewritten files (131 Java files use CRLF).

## 13_overrides.py: changed method signatures

Covers block interaction, use duration, renderer rotations, eye height and dimensions, projectile gravity, portals, spawning and loot hooks,
attribute modifiers, water breathing, mob types and screen backgrounds.

To test in game:
- `canBreatheUnderwater` is final now. Mod entities answer through `IBreathesUnderwater`, read by the `StandUserEntity` mixin.
- Mob types are entity type tags (`undead`, `arthropod`). Players who are zombies now count for inverted healing and harming,
  but not for Smite, which checks the entity type tag only.
- Screens draw their background from `render()` and override `renderBackground` with nothing, so it is not drawn twice.


## 16_vertex_builder.py to 19_networking.py (written without a compile; verify with the next CI run)

- **Vertex builder (16):** `Tesselator#begin` returns the builder, drawing goes through `util/BufferUtil` (skips empty builders).
  `POSITION_COLOR_TEX` and `getPositionColorTexShader` are gone, so vanilla users switched to `POSITION_TEX_COLOR`; the custom core
  shaders keep Position, Color, UV0 through `RCoreVertexFormats`. `TimeStopParticleEngine` was rewritten for
  `ParticleEngine#render(LightTexture, Camera, float)` and no longer touches the model view stack. The `getBuffer(...).color(...)`
  calls before any vertex were removed.
- **Skins (17):** `PlayerSkin` based. `HandRenderer` now always uses the translucent render type (it used cutout for the default skin).
- **Misc (18):** glass checks use `BlockTypeUtil.isGlass`, which excludes ice, slime and honey. Step height is the `STEP_HEIGHT`
  attribute set in constructors, so it throws if a mob's attribute supplier lacks it. Name tag reads use `getBbHeight() + 0.5F`.
- **Networking (19):** common side only. `RoundaboutPayloads.C2S` / `.S2C` must be registered by each loader (Fabric:
  `PayloadTypeRegistry.playC2S/playS2C().register(TYPE, CODEC)` plus a receiver calling `ModNetworking.handleC2S/handleS2C`;
  NeoForge: `RegisterPayloadHandlersEvent`). Messages whose name contains `thread_hop` used to run on the network thread; loader
  receivers run on the main thread, so that shortcut is gone.

Not done, needs a decision or a rewrite:
- Ride offsets: `getMyRidingOffset` / `getPassengersRidingOffset` overrides, the gravity mixins that shadow them, and the
  `getNameTagOffsetY` mixin and override (these now live in entity attachments, `getVehicleAttachmentPoint` and friends).
- Stereo jukebox and music discs: `RecordItem` is gone (discs use `JUKEBOX_PLAYABLE` and `JukeboxSong`), so `StereoBlockEntity`,
  `StereoBlock`, `MusicDiscController`, `StereoRecordItem` and the Fabric/Forge disc registration need a rewrite.
- Particle options still use `ParticleOptions.Deserializer` (`ColorParticleOptions`, `GESkinCrackParticleOptions`); 1.21 wants a `MapCodec` and `StreamCodec`.
