"""多渠道消息分发实现: 企业微信群机器人 / 飞书自定义机器人 / Telegram / HA App."""

from __future__ import annotations

import asyncio
import base64
import hashlib
import hmac
import json
import logging
import time
from typing import Any

import aiohttp

from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    CONF_APP_SERVICE,
    CONF_FEISHU_SECRET,
    CONF_FEISHU_WEBHOOK,
    CONF_TELEGRAM_CHAT_ID,
    CONF_TELEGRAM_TOKEN,
    CONF_WECOM_WEBHOOK,
)

_LOGGER = logging.getLogger(__name__)
_TIMEOUT = aiohttp.ClientTimeout(total=10)


def _plain_text(title: str | None, message: str | None) -> str:
    title = (title or "").strip()
    message = (message or "").strip()
    return f"{title}\n{message}" if title else message


def _truncate_bytes(text: str, limit: int) -> str:
    data = text.encode("utf-8")
    if len(data) <= limit:
        return text
    return data[:limit].decode("utf-8", "ignore")


async def _send_wecom(session: aiohttp.ClientSession, webhook: str, title: str, message: str) -> str:
    title = (title or "").strip()
    message = (message or "").strip()
    content = f"【{title}】\n{message}" if title else message
    content = _truncate_bytes(content, 2000)
    payload = {"msgtype": "text", "text": {"content": content}}
    async with session.post(webhook, json=payload, timeout=_TIMEOUT) as resp:
        text = await resp.text()
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {text[:200]}")
        try:
            data = json.loads(text)
        except ValueError as err:
            raise RuntimeError(f"非 JSON 响应: {text[:200]}") from err
        errcode = data.get("errcode", 0)
        if errcode != 0:
            raise RuntimeError(f"errcode={errcode} {data.get('errmsg', '')}")
    return "ok"


def _feishu_sign(secret: str, timestamp: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}"
    digest = hmac.new(string_to_sign.encode("utf-8"), digestmod=hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


async def _send_feishu(session: aiohttp.ClientSession, webhook: str, secret: str, title: str, message: str) -> str:
    payload: dict[str, Any] = {
        "msg_type": "text",
        "content": {"text": _plain_text(title, message)[:4000]},
    }
    secret = (secret or "").strip()
    if secret:
        ts = str(int(time.time()))
        payload["timestamp"] = ts
        payload["sign"] = _feishu_sign(secret, ts)
    async with session.post(webhook, json=payload, timeout=_TIMEOUT) as resp:
        text = await resp.text()
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {text[:200]}")
        try:
            data = json.loads(text)
        except ValueError as err:
            raise RuntimeError(f"非 JSON 响应: {text[:200]}") from err
        code = data.get("code", data.get("StatusCode", 0))
        if code != 0:
            raise RuntimeError(f"code={code} {data.get('msg', data.get('StatusMessage', ''))}")
    return "ok"


async def _send_telegram(session: aiohttp.ClientSession, token: str, chat_id: str, title: str, message: str) -> str:
    url = f"https://api.telegram.org/bot{token.strip()}/sendMessage"
    payload = {
        "chat_id": chat_id.strip(),
        "text": _plain_text(title, message)[:4000],
        "disable_web_page_preview": True,
    }
    async with session.post(url, json=payload, timeout=_TIMEOUT) as resp:
        text = await resp.text()
        if resp.status != 200:
            raise RuntimeError(f"HTTP {resp.status}: {text[:200]}")
        try:
            data = json.loads(text)
        except ValueError as err:
            raise RuntimeError(f"非 JSON 响应: {text[:200]}") from err
        if not data.get("ok"):
            raise RuntimeError(f"Telegram: {data.get('description', text[:200])}")
    return "ok"


async def _send_app(hass: HomeAssistant, service_name: str, title: str, message: str, data: dict | None) -> str:
    service_name = service_name.strip()
    if "." in service_name:
        domain, svc = service_name.split(".", 1)
    else:
        domain, svc = "notify", service_name
    payload: dict[str, Any] = {"message": message}
    if title:
        payload["title"] = title
    if data:
        payload["data"] = data
    await hass.services.async_call(domain, svc, payload, blocking=True)
    return "ok"


async def async_dispatch(
    hass: HomeAssistant,
    cfg: dict[str, Any],
    title: str = "",
    message: str = "",
    data: dict | None = None,
) -> dict[str, str]:
    """按配置向所有已填写(非空)的渠道分发，返回各渠道结果."""
    cfg = cfg or {}
    tasks: dict[str, asyncio.Future | Any] = {}
    session: aiohttp.ClientSession | None = None

    def _session() -> aiohttp.ClientSession:
        nonlocal session
        if session is None:
            session = async_get_clientsession(hass)
        return session

    wecom = (cfg.get(CONF_WECOM_WEBHOOK) or "").strip()
    feishu = (cfg.get(CONF_FEISHU_WEBHOOK) or "").strip()
    feishu_secret = (cfg.get(CONF_FEISHU_SECRET) or "").strip()
    tg_token = (cfg.get(CONF_TELEGRAM_TOKEN) or "").strip()
    tg_chat = (cfg.get(CONF_TELEGRAM_CHAT_ID) or "").strip()
    app_service = (cfg.get(CONF_APP_SERVICE) or "").strip()

    if wecom:
        tasks["wecom"] = _send_wecom(_session(), wecom, title, message)
    if feishu:
        tasks["feishu"] = _send_feishu(_session(), feishu, feishu_secret, title, message)
    if tg_token and tg_chat:
        tasks["telegram"] = _send_telegram(_session(), tg_token, tg_chat, title, message)
    if app_service:
        tasks["app"] = _send_app(hass, app_service, title, message, data)

    results: dict[str, str] = {}
    if not tasks:
        _LOGGER.warning("统一消息推送未配置任何渠道，消息被忽略: %s %s", title, message)
        return results

    names = list(tasks.keys())
    outs = await asyncio.gather(*tasks.values(), return_exceptions=True)
    for name, out in zip(names, outs):
        if isinstance(out, Exception):
            _LOGGER.warning("统一消息推送 [%s] 发送失败: %s", name, out)
            results[name] = f"error: {out}"
        else:
            _LOGGER.debug("统一消息推送 [%s] 发送成功", name)
            results[name] = str(out)
    return results