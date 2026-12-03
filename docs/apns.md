# APNs.sgmodule

将进入 Shadowrocket 的 APNs 连接交给 `PROXY`，用于排查 Telegram、X 等应用的推送问题。
按需启用，HTTPS 解密可保持关闭。

## 配置方法

先测试当前设置下能否正常收到推送。确需将系统 APNs 连接纳入隧道时，按以下步骤设置。
如果配对了 Apple Watch，先查看下方的兼容性说明。

1. 在 `配置 > 模块 > 右上角 +` 添加并启用 [APNs.sgmodule](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/APNs.sgmodule)。
2. 在 `设置 > 隧道` 先开启 **包括所有网络**，再开启出现的 **包括 APNs**。
3. 断开并重连 Shadowrocket，按下方「验证与排查」检查实际连接。

「包括 APNs」控制系统 APNs 流量是否纳入隧道。模块的分流规则作用于 Shadowrocket 已接管的连接。
[Shadowrocket 手册的隧道设置](https://github.com/LOWERTOP/Shadowrocket#隧道)

## Apple Watch 兼容性

本仓库的真机对照使用 iOS 27.2.1 和 watchOS 27.2.1。开启「包括所有网络」后，显示绿色 iPhone
图标的 Apple Watch 无法加载天气和 App Store。分别关闭「包括 APNs」、停用 APNs 模块或换用
`Main_no_ipv6.conf`，故障仍可复现。关闭「包括所有网络」并重连 VPN 后，手表恢复联网。

Apple 将与配对设备的通信列为系统 VPN 例外。手表借网时，配对 iPhone 还负责代理外网请求。
这些外网请求是否进入 Shadowrocket、在哪一段失败，仍需设备日志确认。全隧道模式下的系统
排除路由行为见 [IPv6 配置说明](ipv6.md#两份主配置)。
[Apple 的 watchOS 联网说明](https://developer.apple.com/documentation/watchos-apps/keeping-your-watchos-app-s-content-up-to-date) ·
[Apple 的配对设备路由例外](https://developer.apple.com/documentation/networkextension/nevpnprotocol/includeallnetworks)

遇到这个问题时，保持「包括所有网络」关闭。此时系统 APNs 连接可能绕过 Shadowrocket，
通过其他账号发送一条新消息，确认 iPhone 锁屏时能否收到推送。按通知设置，提醒可能出现在手表上。
[Apple 的通知显示规则](https://support.apple.com/en-gb/108369)

## 节点建议

为 `PROXY` 选一个稳定的境外节点。系统 APNs 连接实际经该节点转发时，节点故障可能导致推送延迟或丢失。
[Apple 的 VPN 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic)

## 验证与排查

1. 在 `配置 > 测试规则` 查询 `courier.push.apple.com`，应命中 `PROXY`。这一步验证规则匹配。
2. 在 `数据 > 代理` 启用日志。查找 `*.push.apple.com` 的连接，或发往模块所列网段的 TCP 5223
   连接，核对实际策略。缺少域名时，Apple IP 上的 TCP 443 记录也可能来自其他服务。若暂无新日志，
   可重新接入网络后再查。
3. 如果只有个别应用收不到推送，检查该应用在 iPhone 和 Apple Watch 上的通知设置。

[Shadowrocket 手册的代理日志](https://github.com/LOWERTOP/Shadowrocket#代理日志) ·
[Apple 的 APNs 端口和网段说明](https://support.apple.com/en-ie/102266)
