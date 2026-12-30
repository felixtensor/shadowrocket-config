# PassWall2 分流订阅

四个 SRS 文件由 [Main_no_ipv6.conf](../Main_no_ipv6.conf) 生成。节点、DNS 和防火墙仍由路由器管理。

在 PassWall2「分流规则」里按顺序添加以下四条，网络均选 TCP 和 UDP。复制整行订阅内容，再到 sing-box 分流节点指定对应出站。

| 顺序 | 填入字段 | 出站 | 订阅内容 |
| --- | --- | --- | --- |
| 1 | 域名列表 | 直连 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/direct-domain.srs` |
| 2 | 域名列表 | 代理 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/proxy-domain.srs` |
| 3 | IP 列表 | 直连 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/direct-ip.srs` |
| 4 | IP 列表 | 代理 | `rule-set:remote:https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/proxy-ip.srs` |

把局域网、节点直连和防护规则放在前面，随后是上表四条，再接 `geoip:cn` 直连，默认走代理。切换前备份旧规则。若路由器启动时无法直接下载，可按[校验清单](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/sing-box/manifest.json)核对同一版文件，改用 `rule-set:local:/实际路径/文件名.srs`。

## 转换与更新

- 采用策略组的 `policy-select-name`。域名和 IPv4 各自保留首条命中顺序，例如 Apple News 优先于 Apple。两类同时命中时按上表优先匹配域名，可能与原配置交错排列的顺序不同。
- IP-ASN 使用 RIPEstat 公告前缀。跳过 IPv6、USER-AGENT、URL-REGEX 和模块。
- [构建工作流](https://github.com/felixtensor/shadowrocket-config/actions/workflows/sing-box.yml)在相关改动合入 main 后及北京时间每天 02:34 运行，也可手动触发。测试通过后仅将变化发布到 `sing-box` 分支。首次发布成功后链接生效，客户端按自己的周期刷新。

本地验证需要 Python 3.9+、curl 和 sing-box 1.14.6。

```sh
out=$(mktemp -d)
python3 scripts/build_singbox.py "$out"
python3 tests/check_singbox.py "$out"
```
