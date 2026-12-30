"""统一消息推送 - 常量定义."""

DOMAIN = "push_hub"

CONF_WECOM_WEBHOOK = "wecom_webhook"
CONF_FEISHU_WEBHOOK = "feishu_webhook"
CONF_FEISHU_SECRET = "feishu_secret"
CONF_TELEGRAM_TOKEN = "telegram_token"
CONF_TELEGRAM_CHAT_ID = "telegram_chat_id"
CONF_APP_SERVICE = "app_service"

DEFAULT_APP_SERVICE = "notify.mobile_app_pku110"

CHANNEL_KEYS = [
    CONF_WECOM_WEBHOOK,
    CONF_FEISHU_WEBHOOK,
    CONF_FEISHU_SECRET,
    CONF_TELEGRAM_TOKEN,
    CONF_TELEGRAM_CHAT_ID,
    CONF_APP_SERVICE,
]

SERVICE_SEND = "send"