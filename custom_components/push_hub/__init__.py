"""统一消息推送集成入口."""

from __future__ import annotations

import logging

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, SERVICE_SEND
from .notifier import async_dispatch

_LOGGER = logging.getLogger(__name__)

PLATFORMS = ["button"]

SEND_SCHEMA = vol.Schema(
    {
        vol.Optional("title", default=""): cv.string,
        vol.Required("message"): cv.string,
        vol.Optional("data"): dict,
    }
)


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = entry

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    if not hass.services.has_service(DOMAIN, SERVICE_SEND):

        async def _handle_send(call: ServiceCall):
            entries = hass.data.get(DOMAIN) or {}
            entry_obj = entries.get(entry.entry_id) or next(iter(entries.values()), None)
            cfg = {}
            if entry_obj is not None:
                cfg = {**entry_obj.data, **entry_obj.options}
            return await async_dispatch(
                hass,
                cfg,
                call.data.get("title", ""),
                call.data.get("message", ""),
                call.data.get("data"),
            )

        hass.services.async_register(
            DOMAIN,
            SERVICE_SEND,
            _handle_send,
            schema=SEND_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        (hass.data.get(DOMAIN) or {}).pop(entry.entry_id, None)
    return unload_ok