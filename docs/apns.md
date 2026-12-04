# APNs.sgmodule

用于修复 Telegram、X 等应用在国内收不到推送的问题。按需启用，HTTPS 解密可保持关闭。

## 配置方法

1. 需要代理推送时，在 `配置 > 模块 > 右上角 +` 添加并启用 [APNs.sgmodule](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/APNs.sgmodule)。
2. 沿用 [README 的隧道设置](../README.md#必须设置)。关闭「包括所有网络」时，「包括 APNs」为灰色。
   模块只对进入隧道的 APNs 连接分流，重连后查看实际连接和推送。
   [Shadowrocket 手册](https://github.com/LOWERTOP/Shadowrocket#隧道) ·
   [Apple 的 APNs 路由说明](https://developer.apple.com/documentation/networkextension/nevpnprotocol/excludeapns)
3. 若重新接入网络后，代理日志仍没有 APNs 连接，且确需代理，再尝试同时开启「包括所有网络」和「包括 APNs」。
   重连后复测推送和手表借网。手表加载失败时，关闭「包括所有网络」并重连。

## 节点建议

为 `PROXY` 选一个稳定的境外节点。经该节点转发的通知可能随节点故障延迟或丢失。

## 验证与排查

1. 在 `配置 > 测试规则` 查询 `courier.push.apple.com`，应命中 `PROXY`。
2. 在 `数据 > 代理` 开启日志，核对 `*.push.apple.com` 或发往 APNs 网段的 TCP 5223 连接实际走哪条策略。
   只有 Apple IP 和 TCP 443 时，连接也可能来自其他服务。见 [APNs 端口和网段](https://support.apple.com/en-ie/102266)。
3. 锁定 iPhone，用另一账号发消息测试推送。提醒也可能出现在手表上。见 [Apple 通知说明](https://support.apple.com/en-gb/108369)。

## Apple Watch 兼容性

iOS / watchOS 27.2.1 真机复测。让 Watch 只借用 iPhone 网络，把「包括所有网络」按关、开、关切换，
每轮重连 VPN 后搜索 App Store，结果为成功、失败、成功。关闭该开关时，启用 APNs 模块后，
Watch 也能正常借网。

iPhone 日志确认三轮 VPN 均已连接。失败轮次中，系统忽略 `enforceRoutes`，`terminusd` 在 `utun4` 报 `No route to host`。
Shadowrocket 使用 `utun9`，App Store 请求的失败位置仍待定位。

Apple 将配对设备通信排除在 VPN 外。手表借网时，外网请求由 iPhone 代理。
[Apple 的配对设备路由例外](https://developer.apple.com/documentation/networkextension/nevpnprotocol/includeallnetworks) ·
[watchOS 联网说明](https://developer.apple.com/documentation/watchos-apps/keeping-your-watchos-app-s-content-up-to-date)
