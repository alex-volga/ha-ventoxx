"""Select platform for Ventoxx (Mode and Speed selectors)."""
from __future__ import annotations

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    CONF_HOST,
    DOMAIN,
    PRESET_MODES,
    PRESET_RECUPERATION,
)
from .coordinator import VentoxxDataUpdateCoordinator
from .ventoxx_api import VentoxxAPI, encode_fstate

SPEED_OPTIONS = ["1", "2", "3"]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Ventoxx select entities."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator: VentoxxDataUpdateCoordinator = data["coordinator"]
    api: VentoxxAPI = data["api"]
    host = entry.data[CONF_HOST]

    async_add_entities(
        [
            VentoxxModeSelect(coordinator, api, entry.entry_id, host),
            VentoxxSpeedSelect(coordinator, api, entry.entry_id, host),
        ]
    )


class VentoxxModeSelect(CoordinatorEntity[VentoxxDataUpdateCoordinator], SelectEntity):
    """Selector for Ventoxx operating mode."""

    _attr_has_entity_name = True
    _attr_name = "Operating Mode"
    _attr_icon = "mdi:air-filter"
    _attr_options = PRESET_MODES

    def __init__(
        self,
        coordinator: VentoxxDataUpdateCoordinator,
        api: VentoxxAPI,
        entry_id: str,
        host: str,
    ) -> None:
        """Initialize mode select."""
        super().__init__(coordinator)
        self.api = api
        self._attr_unique_id = f"{entry_id}_mode_select"
        dev_title = f"Ventoxx ({api.device_name})" if api.device_name else "Ventoxx Harmony"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=dev_title,
            manufacturer="Ventoxx",
            model="Harmony Smart",
            sw_version=api.sw_version,
            configuration_url=f"http://{host}",
        )

    @property
    def current_option(self) -> str | None:
        """Return the selected mode (preserving last active mode when off)."""
        data = self.coordinator.data or {}
        if data.get("is_on"):
            mode = data.get("preset_mode")
            if mode in PRESET_MODES:
                self.coordinator.last_preset_mode = mode
                return mode
        return self.coordinator.last_preset_mode or PRESET_RECUPERATION

    async def async_select_option(self, option: str) -> None:
        """Change the operating mode."""
        if option not in PRESET_MODES:
            raise ValueError(f"Invalid mode: {option}")

        self.coordinator.last_preset_mode = option
        data = self.coordinator.data or {}
        speed = (
            data.get("speed")
            if data.get("is_on") and data.get("speed") in (1, 2, 3)
            else (self.coordinator.last_speed or 2)
        )
        self.coordinator.last_speed = speed
        fstate = encode_fstate(option, speed)
        await self.api.set_fstate(fstate)
        await self.coordinator.async_request_refresh()


class VentoxxSpeedSelect(CoordinatorEntity[VentoxxDataUpdateCoordinator], SelectEntity):
    """Selector for Ventoxx fan speed."""

    _attr_has_entity_name = True
    _attr_name = "Speed"
    _attr_icon = "mdi:fan-speed-1"
    _attr_options = SPEED_OPTIONS

    def __init__(
        self,
        coordinator: VentoxxDataUpdateCoordinator,
        api: VentoxxAPI,
        entry_id: str,
        host: str,
    ) -> None:
        """Initialize speed select."""
        super().__init__(coordinator)
        self.api = api
        self._attr_unique_id = f"{entry_id}_speed_select"
        dev_title = f"Ventoxx ({api.device_name})" if api.device_name else "Ventoxx Harmony"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=dev_title,
            manufacturer="Ventoxx",
            model="Harmony Smart",
            sw_version=api.sw_version,
            configuration_url=f"http://{host}",
        )

    @property
    def current_option(self) -> str | None:
        """Return the selected speed (1, 2, or 3), preserving last active speed when off."""
        data = self.coordinator.data or {}
        if data.get("is_on"):
            speed = data.get("speed")
            if speed in (1, 2, 3):
                self.coordinator.last_speed = speed
                return str(speed)
        return str(self.coordinator.last_speed or 2)

    async def async_select_option(self, option: str) -> None:
        """Change the fan speed."""
        if option not in SPEED_OPTIONS:
            raise ValueError(f"Invalid speed: {option}")

        speed = int(option)
        self.coordinator.last_speed = speed
        data = self.coordinator.data or {}
        mode = (
            data.get("preset_mode")
            if data.get("is_on") and data.get("preset_mode") in PRESET_MODES
            else (self.coordinator.last_preset_mode or PRESET_RECUPERATION)
        )
        self.coordinator.last_preset_mode = mode
        fstate = encode_fstate(mode, speed)
        await self.api.set_fstate(fstate)
        await self.coordinator.async_request_refresh()
