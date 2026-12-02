# APNs.sgmodule

用于修复 Telegram、X 等应用在国内收不到推送的问题。按需启用，HTTPS 解密可保持关闭。

## 配置方法

1. 在 `配置 > 模块 > 右上角 +` 添加并启用 [APNs.sgmodule](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/APNs.sgmodule)。
2. 在 `设置 > 隧道` 先开启 **包括所有网络**，再开启出现的 **包括APNs**。
3. 在 Shadowrocket 里关闭代理，再重新打开。然后打开手机的飞行模式，再将它关闭。这样可以让 APNs 通过代理建立新的推送连接。

## 节点建议

为 `PROXY` 选一个稳定的境外节点，尽量少切换。启用后，微信等国内应用的推送也走这个节点，节点断线时所有应用的推送都会受影响。

## 验证与排查

1. 在 `配置 > 测试规则` 查询 `courier.push.apple.com`，应命中 `PROXY`。
2. 在 `数据 > 代理` 查看域名以 `push.apple.com` 结尾的连接，确认走 `PROXY`。找不到时，检查「包括APNs」是否开启，再开关一次飞行模式。
3. 确认 APNs 已走代理后，如果个别应用仍收不到推送，可最后尝试重装该应用，让它重新注册推送。
