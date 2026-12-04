# NoDNSLeak.sgmodule

DNS、代理 fallback、节点解析和 53 端口劫持。两份主配置共用，必选。

## 解析路径

```text
DIRECT 域名             -> AliDNS (223.5.5.5/223.6.6.6) / DNSPod (1.12.12.12/120.53.53.53) DoH，直连
DIRECT DNS 失败回退      -> Cloudflare DoH（#proxy&no-h3），经代理
PROXY 域名               -> 代理服务器远端解析
代理节点域名             -> AliDNS / DNSPod IP 直连 DoH，无需明文 DNS bootstrap
进入隧道的 UDP/TCP 53   -> Shadowrocket 劫持
局域网和公司内网域名     -> system 或指定内网 DNS
```

模块只处理进入 Shadowrocket 的流量。按推荐设置关闭「包括所有网络」后，系统仍可按 VPN 的
[排除路由](ipv6.md#隧道与排除路由)绕过隧道。改动隧道设置后请重连，再验证实际解析和出口。

AliDNS 与 DNSPod 均使用证书含 IP SAN 的直连 DoH 地址并附带 `#no-h3`，省去 `[Host]` 静态
映射，同时具备双服务商主备任播冗余。`fallback-dns-server` 附带 `#proxy&no-h3`，避免在
`block-quic = all-proxy` 或无 UDP 节点下先探测 HTTP/3 超时；注意若国内四路 DoH 同时超时，
经代理无 ECS 解析直连域名可能返回海外 CDN IP。

`direct-dns-server` 只覆盖域名类直连规则命中的域名；不带 `no-resolve` 的 IP / `GEOIP`
规则若触发解析则走 `dns-server`。主配置已为所有 `RULE-SET` 和 `GEOIP,CN` 加上
`no-resolve`，正常不会触发后者，两项仍填同一组国内 DoH 兜底。

## STUN

不跟随 [上游 2026-10-15 基底](https://github.com/LOWERTOP/Shadowrocket/commit/e1ee7d7a201fe55cfa3ec8f93d70fd6a76a33a3f)
设置 `stun-response-ip` / `stun-response-ipv6`：启用这两项后，[Shadowrocket 会忽略“禁用 STUN”开关](https://github.com/LOWERTOP/Shadowrocket#隐式参数)
并向 WebRTC 返回伪造的 `1.1.1.1` / `::1`，容易在 `iphey`、`pixelscan` 等纯净度站点触发候选
地址伪造判定。WebRTC 防护统一依赖客户端开启 `设置 > UDP > 禁用 STUN` 直接阻断探测。

## 冲突

不要启用其他会修改这些项的模块：`dns-server`、`direct-dns-server`、`fallback-dns-server`、
`proxy-dns-server`、`hijack-dns`、`stun-response-ip`、`stun-response-ipv6`、`[Host]`、`ipv6`。

浏览器自带的 DoH/DoQ 不走 53 端口，劫持不到。关掉浏览器的“安全 DNS”，或确认它的 DNS 服务
域名走代理。

## 读测试结果

跑 [dnsleaktest](https://www.dnsleaktest.com/)、[browserleaks](https://browserleaks.com/dns)、
[ipleak](https://ipleak.net/)、[test-ipv6](https://test-ipv6.com/)。

| 看到 | 结论 |
| --- | --- |
| 测试生成的未知域名由本地运营商、AliDNS 或 DNSPod 解析 | 有泄露 |
| 国内直连域名用 AliDNS / DNSPod | 正常，设计如此 |
| 测试页显示代理出口侧的 Cloudflare、Google 或代理商递归 DNS | 正常，DNS IP 不需要和出口 IP 相同 |
| IPv6 测试页显示本机运营商地址 | 有流量绕过隧道，先在测试规则里确认测试站命中 `IP检测` |
