# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.3.5] - 2026-12-19

### Fixed
- Fixed selecting speed 2 from `ventoxx-card` and clients that send `67%`: `Math.round(2 * 33.33)` sent `67`, which `math.ceil(percentage_to_ranged_value((1, 3), 67))` (`math.ceil(2.01)`) rounded up to speed `3`.
- Updated `ventoxx-card.js` to send `33 / 66 / 100` (`Math.floor((speed * 100) / 3)`) matching Home Assistant's `ranged_value_to_percentage((1, 3), speed)`.
- Updated `fan.py` with `_percentage_to_speed()` so `1..33 -> 1`, `34..67 -> 2`, `68..100 -> 3` (including `67% -> 2` even with a cached card or third-party clients).

---

## [1.3.4] - 2026-12-19

### Fixed
- Preserved the last active operating mode and speed when the recuperator is turned off (manually or after a power outage) instead of resetting `preset_mode` to `recuperation`.
- Changed `decode_fstate(0)` in `ventoxx_api.py` to return `preset_mode: None` while off.
- Tracked `last_preset_mode` and `last_speed` in `VentoxxDataUpdateCoordinator` only when `is_on` is `True`, and kept `select` entities (`Operating Mode`, `Speed`) synchronized with the last active values when off.
- Added `RestoreEntity` to `VentoxxFan` with `last_preset_mode` and `last_speed_level` attributes so the last active mode and speed survive Home Assistant restarts (while live active hardware state still takes precedence).
- Guarded `ventoxx-card` custom element and `customCards` registration against duplicate loads, and registered `/ventoxx/ventoxx-card.js` once per Home Assistant instance.

---

## [1.3.3] - 2026-11-04

### Added
- Added `brand/` directory inside `custom_components/ventoxx/` in accordance with the modern Home Assistant Brands Proxy standard (`icon.png`, `logo.png`, `dark_icon.png`, `dark_logo.png` and `@2x` versions).

---

## [1.3.2] - 2026-11-04

### Changed
- Card updates (`custom:ventoxx-card`):
  - Power control icon updated to `mdi:power-cycle`.
  - Reordered mode buttons horizontally: **Витяжка** (ліворуч) — **Рекуперація** (по центру) — **Приплив** (праворуч).
  - Mode icons updated:
    - Витяжка: `mdi:home-export-outline`
    - Приплив: `mdi:home-import-outline`
    - Рекуперація: `mdi:sync`

---

## [1.3.1] - 2026-11-04

### Changed
- Replaced fan toolbar SVG icons with official Home Assistant Material Design Icons:
  - `mdi:fan-off` for the off button.
  - `mdi:fan-speed-1`, `mdi:fan-speed-2`, `mdi:fan-speed-3` for speeds 1, 2, and 3.
  - `mdi:air-filter` for the ventilation header icon.

---

## [1.3.0] - 2026-11-04

### Changed
- **Redesigned Lovelace Card (`custom:ventoxx-card`)**:
  - Replaced speed buttons with an integrated fan toolbar: `[Вимкнено]` (fan-off) and speeds `[1]`, `[2]`, `[3]`.
  - Added ventilation unit / heat exchanger icon in the header next to the title.
  - Replaced power toggle icon with standard `⏻` (0_I) power symbol.
  - Removed display and buzzer switches from the card for a cleaner, modern look.
  - Removed role badge to save space and reduce clutter.
  - Added support for customizable card title (`title:` or `name:` configuration options).

---

## [1.2.0] - 2026-11-04

### Added
- **Built-in Interactive Lovelace Card (`custom:ventoxx-card`)**:
  - Automatically registered in Home Assistant frontend.
  - Interactive speed controls (`[1] [2] [3]`) and preset mode buttons (`[Рекуперація] [Приплив] [Витяжка] [Інтенсив]`) with live active state highlighting!
  - Direct display and buzzer toggles.
- **`icons.json` Support**:
  - Native Home Assistant Tile cards with `fan-preset-modes` now display icons (`mdi:sync`, `mdi:arrow-right-bold`, `mdi:arrow-left-bold`, etc.) and automatically highlight the active mode!
- **Device Role & Firmware Version**:
  - Device role sensor (`sensor.ventoxx_harmony_device_role`) showing pairing mode: `Незалежний`, `Головний`, or `Підлеглий`.
  - Firmware version extraction from `upd.html` (`sensor.ventoxx_harmony_firmware_version`).
  - Device network name extraction from `set.html` (`ventoxx-e1ba64`).

---

## [1.1.1] - 2026-11-04

### Added
- Transparent `dark_logo.png` and `dark_icon.png` for Home Assistant dark theme support.
- Centered transparent `logo.png` and `icon.png` for light theme.

---

## [1.1.0] - 2026-11-04

### Added
- Direct Mode Selector (`select.ventoxx_harmony_operating_mode`) with support for all Ventoxx modes:
  - Recuperation (`recuperation`, `<->`)
  - Intake (`intake`, `->`)
  - Exhaust (`exhaust`, `<-`)
  - Intensive Intake (`intensive_intake`, `>==`)
  - Intensive Exhaust (`intensive_exhaust`, `==<`)
- Direct Speed Selector (`select.ventoxx_harmony_speed`) with speeds 1, 2, and 3.
- Official Ventoxx component branding (`icon.png` and `logo.png`).
- Bilingual translations for English (`en`) and Ukrainian (`uk`).
- Examples and documentation for custom Lovelace cards and power-outage recovery automations.

### Fixed
- Fixed inverted Display switch logic (`switch.ventoxx_harmony_display`): turning ON in Home Assistant now properly enables the display illumination on the physical device.

---

## [1.0.0] - 2026-11-04

### Added
- Initial release of Ventoxx Harmony Smart local integration for Home Assistant.
- Full local HTTP communication over port 80 without Tuya Cloud dependency.
- Fan entity (`fan.ventoxx_harmony_fan`) supporting on/off, speed levels, and preset modes.
- Switch entities for buzzer (`switch.ventoxx_harmony_buzzer`) and display (`switch.ventoxx_harmony_display`).
- Diagnostic sensors for operating mode, error codes, and pairing state.
- HACS compatibility.
