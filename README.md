# Shadowrocket Config

适用于 macOS、iOS 和 iPadOS。基于 LOWERTOP / Johnshall 的懒人配置维护，默认国内直连、
国外和未知域名代理，并针对 DNS 泄露做了加固。

## 主配置

二选一，只启用一个。默认 `Main.conf`；IPv6 链路不稳时换 `Main_no_ipv6.conf`，典型症状是
微信一直显示连接中。

| 文件 | 说明 | 订阅链接 | 文档 |
| --- | --- | --- | --- |
| `Main.conf` | 启用 AAAA 查询 | [link](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/Main.conf) | [说明](docs/ipv6.md) |
| `Main_no_ipv6.conf` | 关闭 AAAA 查询 | [link](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/Main_no_ipv6.conf) | [说明](docs/ipv6.md) |

## 模块

| 模块 | 用途 | 必选 | 订阅链接 | 文档 |
| --- | --- | --- | --- | --- |
| `NoDNSLeak.sgmodule` | DNS、代理 fallback、节点解析、53 端口劫持 | 是 | [link](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/core/NoDNSLeak.sgmodule) | [说明](docs/nodnsleak.md) |
| `YouTube.sgmodule` | iOS / iPadOS 客户端去广告、拦遥测、画中画、后台播放 | 否 | [link](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/YouTube.sgmodule) | [说明](docs/youtube.md) |
| `APNs.sgmodule` | 将进入隧道的 APNs 连接交给代理 | 否 | [link](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/APNs.sgmodule) | [说明](docs/apns.md) |
| `CorpDirect.example.sgmodule` | 公司网段与内网 DNS 模板 | 否 | 复制为本地文件 | [说明](docs/corpdirect.md) |

## 安装

1. `配置 > 右上角 + > 下载配置` 添加一份主配置。
2. `配置 > 模块 > 右上角 +` 添加并启用 `NoDNSLeak.sgmodule`。其他模块按需添加，设置见上表对应的文档。
3. 首页添加自己的节点订阅。订阅 URL、节点密码、UUID、私钥都不要提交到 Git。
4. 对主配置执行一次“使用配置”，断开并重新连接；全局路由选择“配置”。

## 推荐设置

- `设置 > 代理 > 代理类型 > None`（TUN Only，主配置已通过 `compatibility-mode = 3` 强制锁定）。
- `设置 > 隧道 > 包括所有网络`：关闭。按旧说明开启过的用户请手动关闭，再断开并重连 VPN。
- `设置 > 隧道 > 强制路由`：开启，让系统按 VPN 的纳入和排除路由转发。
- `设置 > 隧道 > 包括本地网络`：可见时关闭。
- `设置 > UDP > 启用转发`：节点支持 UDP 时开启。
- `设置 > UDP > 禁用 STUN`：开启。
- `设置 > GeoLite2 数据库`：填好国家与 ASN 数据源并开启自动后台更新，见 [GeoIP 说明](docs/geoip.md)。
- `配置文件 ⓘ > 通用 > 启用IPv6`：跟随主配置，不要手动改，切换请换配置文件。

关闭「包括所有网络」后，由 VPN 的纳入和排除路由决定流量去向，部分系统连接（如 APNs）可能绕过隧道。
本仓库真机复测中，手表借用 iPhone 网络时，开启这个开关会导致 App Store 加载失败，关闭并重连后恢复。
[APNs 配置与 Apple Watch 实测](docs/apns.md)

## 验证

在 `配置 > 测试规则` 检查规则匹配：

```text
router.asus.com                   -> DIRECT
www.xiaohongshu.com               -> DIRECT
sns-webpic-qc.xhscdn.com          -> DIRECT
tieba.baidu.com                   -> DIRECT
dl.steam.ksyna.com                -> DIRECT
www.google.com                    -> 代理策略
aistudio.google.com               -> AI
www.apple.com                     -> 苹果服务（默认 DIRECT）
www.icloud.com                    -> 苹果服务（默认 DIRECT）
gspe1-ssl.ls.apple.com             -> PROXY（AppleNews 优先）
browserleaks.com                  -> IP检测
ping0.cc                          -> IP检测
随机字符串.dns4.browserleaks.net  -> IP检测
223.5.5.5                         -> GEOIP CN / DIRECT
1.1.1.1                           -> FINAL / PROXY
240e::1                           -> GEOIP CN / DIRECT
2606:4700:4700::1111              -> FINAL / PROXY
```

| 自维护规则集 | 策略组 | 用途 |
| --- | --- | --- |
| [AI.list](rules/AI.list) | `AI` | OpenAI、Claude、Gemini 等 AI 服务 |
| [IPCheck.list](rules/IPCheck.list) | `IP检测`（默认跟随 `PROXY`） | IP 查询、纯度和泄露检测 |

要核对某个服务的出口，将 `IP检测` 切到与该服务策略组相同的选项。修改规则集后，重新「使用配置」使其生效。

页面显示的是节点的落地出口 IP，中转 / IPLC 节点会和订阅里的服务器地址不同，属正常。ipcheck.ing、
ip.skk.moe 的国内来源故意走直连，那一栏显示本地 IP 说明分流正常。
重连后实际打开一个直连站点和一个代理站点，在 `数据 > 代理` 核对策略，在 `DNS` 日志中核对解析。
DNS 泄露测试见 [NoDNSLeak 说明](docs/nodnsleak.md#读测试结果)。

## 参考

- [LOWERTOP](https://lowertop.github.io/Shadowrocket/lazy_group.conf)
- [Johnshall](https://github.com/Johnshall/Shadowrocket-ADBlock-Rules-Forever)
- [社区手册](https://github.com/LOWERTOP/Shadowrocket)
