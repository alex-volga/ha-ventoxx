"""Fan entity for Ventoxx."""
from __future__ import annotations

import math
from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util.percentage import (
    int_states_in_range,
    percentage_to_ranged_value,
    ranged_value_to_percentage,
)

from .const import (
    CONF_HOST,
    DOMAIN,
    PRESET_MODES,
    PRESET_RECUPERATION,
)
from .coordinator import VentoxxDataUpdateCoordinator
from .ventoxx_api import VentoxxAPI, encode_fstate

SPEED_RANGE = (1, 3)


def _percentage_to_speed(percentage: int) -> int:
    """Convert percentage (1-100) to discrete Ventoxx speed (1-3).

    Treats 67% (Math.round(2 * 33.33) / round(200 / 3)) as speed 2 instead of
    rounding up to speed 3.
    """
    if percentage <= 33:
        return 1
    if percentage <= 67:
        return 2
    return 3


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Ventoxx fan entity."""
    data = hass.data[DOMAIN][entry.entry_id]
    coordinator: VentoxxDataUpdateCoordinator = data["coordinator"]
    api: VentoxxAPI = data["api"]
    host = entry.data[CONF_HOST]

    async_add_entities([VentoxxFan(coordinator, api, entry.entry_id, host)])


class VentoxxFan(CoordinatorEntity[VentoxxDataUpdateCoordinator], RestoreEntity, FanEntity):
    """Representation of a Ventoxx fan."""

    _attr_has_entity_name = True
    _attr_name = "Fan"
    _attr_preset_modes = PRESET_MODES
    _attr_supported_features = (
        FanEntityFeature.SET_SPEED
        | FanEntityFeature.PRESET_MODE
        | FanEntityFeature.TURN_ON
        | FanEntityFeature.TURN_OFF
    )

    def __init__(
        self,
        coordinator: VentoxxDataUpdateCoordinator,
        api: VentoxxAPI,
        entry_id: str,
        host: str,
    ) -> None:
        """Initialize the fan."""
        super().__init__(coordinator)
        self.api = api
        self._entry_id = entry_id
        self._host = host
        self._attr_unique_id = f"{entry_id}_fan"
        dev_title = f"Ventoxx ({api.device_name})" if api.device_name else "Ventoxx Harmony"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry_id)},
            name=dev_title,
            manufacturer="Ventoxx",
            model="Harmony Smart",
            sw_version=api.sw_version,
            configuration_url=f"http://{host}",
        )
        self._last_speed = coordinator.last_speed or 2
        self._last_mode = coordinator.last_preset_mode or PRESET_RECUPERATION

    async def async_added_to_hass(self) -> None:
        """Restore last active mode and speed across HA restarts."""
        await super().async_added_to_hass()
        last_state = await self.async_get_last_state()
        if last_state is None:
            return

        attrs = last_state.attributes or {}

        # Only restore from HA history if live device data didn't already provide an active state.
        if self.coordinator.last_preset_mode is None:
            saved_mode = attrs.get("last_preset_mode")
            if saved_mode in PRESET_MODES:
                self._last_mode = saved_mode
                self.coordinator.last_preset_mode = saved_mode
            elif last_state.state == "on" and attrs.get("preset_mode") in PRESET_MODES:
                self._last_mode = attrs["preset_mode"]
                self.coordinator.last_preset_mode = attrs["preset_mode"]
        else:
            self._last_mode = self.coordinator.last_preset_mode

        if self.coordinator.last_speed is None:
            saved_speed = attrs.get("last_speed_level")
            if saved_speed in (1, 2, 3):
                self._last_speed = int(saved_speed)
                self.coordinator.last_speed = int(saved_speed)
            elif attrs.get("speed_level") in (1, 2, 3):
                self._last_speed = int(attrs["speed_level"])
                self.coordinator.last_speed = int(attrs["speed_level"])
            elif attrs.get("percentage"):
                try:
                    pct = float(attrs["percentage"])
                    if pct > 0:
                        speed = max(1, min(3, math.ceil(percentage_to_ranged_value(SPEED_RANGE, pct))))
                        self._last_speed = speed
                        self.coordinator.last_speed = speed
                except (TypeError, ValueError):
                    pass
        else:
            self._last_speed = self.coordinator.last_speed

    @property
    def speed_count(self) -> int:
        """Return the number of speeds."""
        return int_states_in_range(SPEED_RANGE)

    @property
    def is_on(self) -> bool:
        """Return true if fan is on."""
        return bool((self.coordinator.data or {}).get("is_on", False))

    @property
    def percentage(self) -> int | None:
        """Return current speed percentage."""
        if not self.is_on:
            return 0
        speed = (self.coordinator.data or {}).get("speed", 0)
        if speed in (1, 2, 3):
            self._last_speed = speed
            self.coordinator.last_speed = speed
            return ranged_value_to_percentage(SPEED_RANGE, speed)
        return 0

    @property
    def preset_mode(self) -> str | None:
        """Return the current (or last active) preset mode."""
        if self.is_on:
            mode = (self.coordinator.data or {}).get("preset_mode")
            if mode in PRESET_MODES:
                self._last_mode = mode
                self.coordinator.last_preset_mode = mode
                return mode
        return self.coordinator.last_preset_mode or self._last_mode

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return extra state attributes."""
        data = self.coordinator.data or {}
        dstate = data.get("dstate", 0)
        pairing_map = {0: "Незалежний", 1: "Головний", 2: "Підлеглий"}
        return {
            "device_name": self.api.device_name,
            "firmware_version": self.api.sw_version,
            "role": pairing_map.get(dstate, "Незалежний"),
            "speed_level": data.get("speed"),
            "last_speed_level": self.coordinator.last_speed or self._last_speed,
            "last_preset_mode": self.coordinator.last_preset_mode or self._last_mode,
            "fstate_raw": data.get("fstate"),
            "derror": data.get("derror"),
            "dstate": dstate,
            "buzzer": bool(data.get("buzzst", 0)),
            "display": not bool(data.get("dispst", 0)),
        }

    async def async_turn_on(
        self,
        percentage: int | None = None,
        preset_mode: str | None = None,
        **kwargs: Any,
    ) -> None:
        """Turn on the fan."""
        if percentage is not None:
            speed = _percentage_to_speed(percentage)
            self._last_speed = speed
            self.coordinator.last_speed = speed
        else:
            speed = self.coordinator.last_speed or self._last_speed or 2

        if preset_mode is not None:
            if preset_mode not in PRESET_MODES:
                raise ValueError(f"Invalid preset mode: {preset_mode}")
            mode = preset_mode
            self._last_mode = mode
            self.coordinator.last_preset_mode = mode
        else:
            mode = self.coordinator.last_preset_mode or self._last_mode or PRESET_RECUPERATION

        fstate = encode_fstate(mode, speed)
        await self.api.set_fstate(fstate)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs: Any) -> None:
        """Turn off the fan while keeping the last active mode and speed."""
        if self.is_on:
            data = self.coordinator.data or {}
            mode = data.get("preset_mode")
            speed = data.get("speed")
            if mode in PRESET_MODES:
                self._last_mode = mode
                self.coordinator.last_preset_mode = mode
            if speed in (1, 2, 3):
                self._last_speed = speed
                self.coordinator.last_speed = speed
        await self.api.set_fstate(0)
        await self.coordinator.async_request_refresh()

    async def async_set_percentage(self, percentage: int) -> None:
        """Set the speed percentage of the fan."""
        if percentage == 0:
            await self.async_turn_off()
            return

        speed = _percentage_to_speed(percentage)
        self._last_speed = speed
        self.coordinator.last_speed = speed
        mode = self.coordinator.last_preset_mode or self._last_mode or PRESET_RECUPERATION
        fstate = encode_fstate(mode, speed)
        await self.api.set_fstate(fstate)
        await self.coordinator.async_request_refresh()

    async def async_set_preset_mode(self, preset_mode: str) -> None:
        """Set new preset mode."""
        if preset_mode not in PRESET_MODES:
            raise ValueError(f"Invalid preset mode: {preset_mode}")

        self._last_mode = preset_mode
        self.coordinator.last_preset_mode = preset_mode
        speed = self.coordinator.last_speed or self._last_speed or 2
        fstate = encode_fstate(preset_mode, speed)
        await self.api.set_fstate(fstate)
        await self.coordinator.async_request_refresh()
