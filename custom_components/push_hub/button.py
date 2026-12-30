"""测试按钮: 一键给所有已启用渠道发送测试消息."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .notifier import async_dispatch


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    async_add_entities([PushHubTestButton(hass, entry)])


class PushHubTestButton(ButtonEntity):
    _attr_has_entity_name = True
    _attr_translation_key = "test"
    _attr_unique_id = "push_hub_test_button"

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="统一消息推送",
            manufacturer="PushHub",
            model="多渠道消息推送",
            entry_type=DeviceEntryType.SERVICE,
        )

    async def async_press(self) -> None:
        cfg = {**self._entry.data, **self._entry.options}
        now = dt_util.now().strftime("%Y-%m-%d %H:%M:%S")
        await async_dispatch(
            self.hass,
            cfg,
            "✅ 统一消息推送测试",
            f"测试时间：{now}\n这是一条来自 Home Assistant 统一消息推送的测试消息。",
            None,
        )