# 统一消息推送 (push_hub)

Home Assistant 自定义集成：把全屋告警统一路由到一个服务，按“填哪个发哪个”分发到多个渠道，所有参数都能在界面里随时修改。

## 支持渠道

| 渠道 | 需要填写 |
| --- | --- |
| 企业微信群机器人 | Webhook 地址（形如 `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=...`） |
| 飞书自定义机器人 | Webhook 地址；如开启“签名校验”，再填签名密钥 |
| Telegram Bot | Bot Token + Chat ID |
| HA App 通知 | 任意 notify 服务名，默认 `notify.mobile_app_pku110`，原样透传 title/message/data（含图片、点击跳转等） |

留空的渠道不启用；任一渠道失败不影响其他渠道。

## 使用

- 服务：`push_hub.send`，参数 `title` / `message` / `data`（与 `notify.mobile_app_pku110` 兼容）
- 测试：集成设备页面里的“发送测试消息”按钮，或直接调用一次 `push_hub.send`
- 修改配置：设置 → 设备与服务 → 统一消息推送 → **配置**

## 安装

在 HACS / Marketplace 添加本仓库并安装 `push_hub` 集成，重启 Home Assistant 后在“设备与服务”中添加“统一消息推送”。