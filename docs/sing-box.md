# sing-box 分流订阅

使用 PassWall2 的 sing-box 分流节点时，可直接订阅四个 SRS 文件。规则来自 [Main_no_ipv6.conf](../Main_no_ipv6.conf)，节点凭据、DNS 和防火墙设置留在本机。继续使用 Shadowrocket 的设备无需改动。

## PassWall2

首次合并后，等 [sing-box rules](https://github.com/felixtensor/shadowrocket-config/actions/workflows/sing-box.yml) 的发布任务成功，再检查 [文件清单](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/manifest.json)。清单提供文件名、策略和 SHA-256，仅供核对。PassWall2 使用下面四行，每条分流规则填一行，保留 `rule-set:remote:` 前缀。

在「分流规则」里按以下顺序添加四条规则，网络均选 TCP 和 UDP。回到 sing-box 分流节点，逐条指定出站。「代理」可以选自己的代理节点，也可以在默认出站已指向代理时选择「默认」。

| 顺序 | 填入字段 | 出站 | 订阅内容 |
| --- | --- | --- | --- |
| 1 | 域名列表 | 直连 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/direct-domain.srs` |
| 2 | 域名列表 | 代理 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/proxy-domain.srs` |
| 3 | IP 列表 | 直连 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/direct-ip.srs` |
| 4 | IP 列表 | 代理 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/proxy-ip.srs` |

保留本地网络、代理服务器直连和自定义防护规则在前。四条规则后接 `geoip:cn` 直连，最后默认代理。旧规则若继续排在前面会先命中。切换前备份原分流，确认路由器在代理尚未启动时也能下载文件。无法直连下载时可先下载同一版本的四个文件，改用 `rule-set:local:/实际路径/文件名.srs`。

这些链接由 sing-box 加载，和 PassWall2 的节点订阅、GeoIP 更新各自独立。上游发布与客户端刷新有时间差，四个文件也可能在不同时刻刷新。

## 转换范围

- 读取策略组的 `policy-select-name`，将服务组归为直连或代理。Shadowrocket 客户端临时切换的节点不会同步。
- 域名和 IPv4 各自保留首条匹配优先级。例如 Apple News 早于 Apple，SteamCN 早于 Steam。域名和目标 IP 同时可用时，上表让域名优先，可能与原配置交错排列的 IP 规则有差异。未匹配的目标交给后续规则。
- 处理域名、后缀、关键词、通配符、IPv4 CIDR 和外部列表。IP-ASN 使用 RIPEstat 公告前缀快照。跳过 IPv6、USER-AGENT 和 URL-REGEX，不转换模块或设备侧设置。

## 维护

修改主配置和规则列表即可。工作流在相关改动合并到 main 后构建，也会每天北京时间 02:34 检查外部列表，可从 Actions 手动运行。PR 仅构建和测试。测试通过且文件有变化时，工作流才更新独立的 `sing-box` 分支。失败时保留上一次发布。

本地检查需要 Python 3.9+、curl 和 sing-box 1.14.6。以下命令在仓库根目录运行，输出留在临时目录。

```sh
out=$(mktemp -d)
python3 scripts/build_singbox.py "$out"
python3 tests/check_singbox.py "$out"
```
