# YouTube.sgmodule

适用于 iOS / iPadOS 上的 YouTube 和 YouTube Music，提供去广告、拦截遥测、画中画和后台播放。按需启用。

## 配置方法

1. 在 `配置 > 模块 > 右上角 +` 添加并启用 [YouTube.sgmodule](https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/modules/apps/YouTube.sgmodule)。
2. 在 Shadowrocket 开启 HTTPS 解密，安装并信任 CA 证书，将「全局路由」设为「配置」。
3. 需要后台播放时，在 `YouTube > 设置` 的列表底部开启「后台播放」，然后强制退出并重开 YouTube。

## 验证与排查

用一个没看过的视频测试，避免命中缓存。

- 功能均未生效时，检查 HTTPS 解密、CA 证书信任状态和全局路由。
- 只有后台播放未生效时，检查 YouTube 设置底部的「后台播放」开关。
- 部分地区的客户端使用加密的播放器响应，可能只能拦截部分广告，画中画和后台播放也可能失效。

## 解密范围

本模块仅解密 `youtubei.googleapis.com`、`www.youtube.com` 和 `s.youtube.com`，
不解密 `*.googlevideo.com` 视频流。

搭配 [NoDNSLeak](nodnsleak.md) 使用时，`block-quic = all-proxy` 会阻止代理流量使用 QUIC。
视频连接回退到 TCP 属正常现象，无需调整全局设置。

## 可选参数

`argument="{}"` 使用默认值。例如，要将字幕翻译成简体中文并隐藏 Shorts 按钮，将模块脚本的参数改为 `argument="{\"captionLang\":\"zh-Hans\",\"blockShorts\":true}"`。

| 参数 | 默认 | 说明 |
| --- | --- | --- |
| `captionLang` | `off` | 字幕翻译目标语言，填 Google Translate 语言代码 |
| `blockUpload` | `true` | 隐藏上传按钮 |
| `blockImmersive` | `true` | 隐藏选段按钮 |
| `blockShorts` | `false` | 隐藏 Shorts 按钮 |
| `debug` | `false` | 输出更多日志 |

脚本版本由模块的 `script-path` 固定，来源为 [Maasea/sgmodule](https://github.com/Maasea/sgmodule)。
