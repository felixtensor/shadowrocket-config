# IPv6

`Main.conf` 和 `Main_no_ipv6.conf` 的差异与已知限制。

## 两份主配置

两份配置均为 `prefer-ipv6 = false`，只差 `[General]` 的两个开关：`ipv6`、`ipv6-only-if-no-ipv4-dns`。
`ipv6` 控制 Shadowrocket 的 AAAA 查询，`ipv6-only-if-no-ipv4-dns` 控制仅有 IPv6 DNS 时的网络识别。
系统仍可建立 IPv6 连接，代理流量的出口 IP 族由节点决定。需要切换时换用另一份配置文件。

## 隧道与排除路由

两份配置共用分流规则和 `tun-excluded-routes`。后者按 IP 网段绕过 TUN，列表包含
`::1/128`、`fc00::/7`、`fe80::/10`、`ff00::/8` 等本地 IPv6 网段。
[Shadowrocket 手册的通用参数](https://github.com/LOWERTOP/Shadowrocket#通用参数)

- **推荐设置**是关闭「包括所有网络」、开启「强制路由」。系统将 VPN 纳入路由绑定到隧道，
  将排除路由绑定到当前主网络接口。
- 开启「包括所有网络」（`includeAllNetworks`）后，系统忽略 VPN 配置中的 `excludedRoutes`
  和「强制路由」（`enforceRoutes`）。系统定义的例外仍适用。

[Apple 的 VPN 路由说明](https://developer.apple.com/documentation/networkextension/routing-your-vpn-network-traffic) ·
[WWDC 对排除路由的说明](https://developer.apple.com/videos/play/wwdc2025/234/?time=374)

## 已知限制

- 国内 DoH 默认填 IPv4 地址：带 NAT64 的纯 IPv6 网络由 `ipv6-only-if-no-ipv4-dns = true`
  合成访问；无 NAT64 的纯 IPv6 网络需自行补充 `https://[2400:3200::1]/dns-query#no-h3`。
- 即使 `ipv6 = false`，节点域名能解析出 AAAA 时仍会走节点的 IPv6 地址。
- 内置 Country MMDB 是否含 IPv6 段未知，换成 [GeoIP 说明](geoip.md) 里的数据库后已实测覆盖 CN IPv6。
- WebRTC 的 IPv6 泄露靠 `设置 > UDP > 禁用 STUN` 兜，这项必须开，原因见 [NoDNSLeak 说明](nodnsleak.md#stun)。
