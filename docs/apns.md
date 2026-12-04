# APNs.sgmodule

将进入 Shadowrocket 的 APNs 连接交给 `PROXY`，用于排查 Telegram、X 等应用的推送问题。
按需启用，HTTPS 解密可保持关闭。

## 配置方法

1. 先用[推荐隧道设置](../README.md#推荐设置)测试推送。需要代理 APNs 时，在 `配置 > 模块 > 右上角 +`
   添加并启用 [APNs.sgmodule](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/APNs.sgmodule)。
2. 保持「包括所有网络」关闭。如果界面提供「包括 APNs」，可按需开启。重连后检查实际连接和推送。
3. 如果确需让系统 APNs 走代理，但重新接入网络后仍查不到 APNs 连接，可试开「包括所有网络」
   和「包括 APNs」。重连后复测推送及手表借网（如有）。若手表加载失败，关闭「包括所有网络」并重连。

APNs 模块只对已进入 Shadowrocket 的连接分流。Apple 的 `excludeAPNs` 控制全隧道模式下的 APNs 例外。
「包括所有网络」关闭时，APNs 仍可能绕过隧道，实际走向以连接日志为准。
[Apple 的 APNs 路由说明](https://developer.apple.com/documentation/networkextension/nevpnprotocol/excludeapns) ·
[Shadowrocket 手册的隧道设置](https://github.com/LOWERTOP/Shadowrocket#隧道)

## Apple Watch 兼容性

在 iOS 27.2.1 和 watchOS 27.2.1 上，开启「包括所有网络」后，手表借用 iPhone 网络时曾无法
加载天气和 App Store。分别关闭「包括 APNs」、停用 APNs 模块或换用 `Main_no_ipv6.conf`，故障仍可复现。
2026 年 12 月 4 日复测时保持手表借用 iPhone 网络，按「关 → 开 → 关」切换「包括所有网络」，
每轮重连 VPN 后搜索 Watch App Store，结果依次为成功、失败、成功。额外实测中，同时启用
APNs 模块和「包括 APNs」、保持「包括所有网络」关闭时，手表仍可正常借网。

复现时可关闭手表自身的 Wi-Fi 和蜂窝网络，保留蓝牙，并固定 iPhone 的网络和代理节点。

iPhone 日志确认三轮 VPN 均已连接。全隧道开启时，系统记录忽略 `enforceRoutes`，随后
`terminusd` 在 `utun4` 上出现 `No route to host`，前后关闭的两轮未见同类错误。
Shadowrocket 隧道使用 `utun9`，具体哪一段导致 App Store 请求失败仍待定位。

Apple 将 iPhone 与配对设备的通信列为 VPN 例外。手表经 iPhone 代理外网请求是借网时的另一段连接。
全隧道对纳入和排除路由的影响见 [隧道与排除路由](ipv6.md#隧道与排除路由)。
[Apple 的 watchOS 联网说明](https://developer.apple.com/documentation/watchos-apps/keeping-your-watchos-app-s-content-up-to-date) ·
[Apple 的配对设备路由例外](https://developer.apple.com/documentation/networkextension/nevpnprotocol/includeallnetworks)

## 节点建议

为 `PROXY` 选一个稳定的境外节点。系统 APNs 连接实际经该节点转发时，节点故障可能导致推送延迟或丢失。
[Apple 的 VPN 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic)

## 验证与排查

1. 在 `配置 > 测试规则` 查询 `courier.push.apple.com`，应命中 `PROXY`。这一步验证规则匹配。
2. 在 `数据 > 代理` 启用日志。查找 `*.push.apple.com` 的连接，或发往模块所列网段的 TCP 5223
   连接，核对实际策略和 `PROXY` 选用的节点。若连接走其他策略，先检查模块和规则匹配。
   缺少域名时，Apple IP 上的 TCP 443 记录也可能来自其他服务。若暂无新日志，可重新接入网络后再查。
3. 锁定 iPhone，用另一账号给目标应用发一条新消息，确认通知送达。按通知设置，提醒可能出现在手表上。
   若只有个别应用收不到推送，检查该应用在 iPhone 和 Apple Watch 上的通知设置。

[Shadowrocket 手册的代理日志](https://github.com/LOWERTOP/Shadowrocket#代理日志) ·
[Apple 的 APNs 端口和网段说明](https://support.apple.com/en-ie/102266) ·
[Apple 的通知显示规则](https://support.apple.com/en-gb/108369)
