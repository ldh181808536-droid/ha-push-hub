"""统一消息推送 - 配置流程 / 选项流程 (界面里随时可改)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .const import (
    CONF_APP_SERVICE,
    CONF_FEISHU_SECRET,
    CONF_FEISHU_WEBHOOK,
    CONF_TELEGRAM_CHAT_ID,
    CONF_TELEGRAM_TOKEN,
    CONF_WECOM_WEBHOOK,
    DEFAULT_APP_SERVICE,
    DOMAIN,
)


def _validate(raw: dict[str, Any]) -> tuple[dict[str, str], dict[str, str]]:
    cleaned = {k: str(raw.get(k) or "").strip() for k in (
        CONF_WECOM_WEBHOOK,
        CONF_FEISHU_WEBHOOK,
        CONF_FEISHU_SECRET,
        CONF_TELEGRAM_TOKEN,
        CONF_TELEGRAM_CHAT_ID,
        CONF_APP_SERVICE,
    )}
    errors: dict[str, str] = {}

    for key in (CONF_WECOM_WEBHOOK, CONF_FEISHU_WEBHOOK):
        val = cleaned[key]
        if val and not (val.startswith("http://") or val.startswith("https://")):
            errors["base"] = "invalid_url"
            return cleaned, errors

    if bool(cleaned[CONF_TELEGRAM_TOKEN]) != bool(cleaned[CONF_TELEGRAM_CHAT_ID]):
        errors["base"] = "telegram_incomplete"
        return cleaned, errors

    if cleaned[CONF_APP_SERVICE] and "." not in cleaned[CONF_APP_SERVICE]:
        errors["base"] = "invalid_app_service"
        return cleaned, errors

    if not (
        cleaned[CONF_WECOM_WEBHOOK]
        or cleaned[CONF_FEISHU_WEBHOOK]
        or (cleaned[CONF_TELEGRAM_TOKEN] and cleaned[CONF_TELEGRAM_CHAT_ID])
        or cleaned[CONF_APP_SERVICE]
    ):
        errors["base"] = "no_channel"

    return cleaned, errors


def _schema(defaults: dict[str, Any]) -> vol.Schema:
    def d(key: str) -> str:
        val = defaults.get(key)
        if val is None and key == CONF_APP_SERVICE:
            val = DEFAULT_APP_SERVICE
        return str(val or "")

    return vol.Schema(
        {
            vol.Optional(CONF_WECOM_WEBHOOK, default=d(CONF_WECOM_WEBHOOK)): TextSelector(),
            vol.Optional(CONF_FEISHU_WEBHOOK, default=d(CONF_FEISHU_WEBHOOK)): TextSelector(),
            vol.Optional(CONF_FEISHU_SECRET, default=d(CONF_FEISHU_SECRET)): TextSelector(
                TextSelectorConfig(type=TextSelectorType.PASSWORD)
            ),
            vol.Optional(CONF_TELEGRAM_TOKEN, default=d(CONF_TELEGRAM_TOKEN)): TextSelector(),
            vol.Optional(CONF_TELEGRAM_CHAT_ID, default=d(CONF_TELEGRAM_CHAT_ID)): TextSelector(),
            vol.Optional(CONF_APP_SERVICE, default=d(CONF_APP_SERVICE)): TextSelector(),
        }
    )


class PushHubConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """添加集成时的配置流程."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        errors: dict[str, str] = {}
        defaults: dict[str, Any] = {CONF_APP_SERVICE: DEFAULT_APP_SERVICE}
        if user_input is not None:
            cleaned, errors = _validate(user_input)
            defaults = cleaned
            if not errors:
                return self.async_create_entry(title="统一消息推送", data=cleaned)

        return self.async_show_form(
            step_id="user",
            data_schema=_schema(defaults),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: config_entries.ConfigEntry) -> config_entries.OptionsFlow:
        return PushHubOptionsFlow()


class PushHubOptionsFlow(config_entries.OptionsFlow):
    """随时修改各渠道配置."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        entry = self.config_entry
        current = {**entry.data, **entry.options}
        if not current.get(CONF_APP_SERVICE) and CONF_APP_SERVICE not in entry.options and CONF_APP_SERVICE not in entry.data:
            current[CONF_APP_SERVICE] = DEFAULT_APP_SERVICE

        errors: dict[str, str] = {}
        if user_input is not None:
            cleaned, errors = _validate(user_input)
            if not errors:
                return self.async_create_entry(title="", data=cleaned)
            current = cleaned

        return self.async_show_form(
            step_id="init",
            data_schema=_schema(current),
            errors=errors,
        )