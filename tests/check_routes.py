"""Static domain routing checks. Run with Python 3 and curl."""
import fnmatch
import ipaddress
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read_config(filename, ipv6):
    text = (ROOT / filename).read_text()
    for key in ("ipv6", "ipv6-only-if-no-ipv4-dns"):
        setting = f"{key} = {ipv6}"
        assert setting in text.splitlines(), setting
        text = text.replace("\n" + setting, f"\n{key} = VERSION")
    return text.split("\n", 1)[1]


def rules_from(url):
    if "/felixtensor/shadowrocket-config/main/rules/" in url:
        return (ROOT / "rules" / url.split("/main/rules/")[1]).read_text().splitlines()
    assert (url.startswith("https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/")
            or url == "https://raw.githubusercontent.com/Loyalsoldier/surge-rules/release/direct.txt"), url
    data = subprocess.check_output([
        "curl", "-fsSL", "--retry", "2", "--retry-all-errors",
        "--max-time", "30", url
    ], text=True)
    assert data.strip() and not data.lstrip().startswith("<"), url
    lines = data.splitlines()
    if url.endswith("/direct.txt"):
        assert ".cn" in lines and ".qq.com" in lines, url
    else:
        assert any(line.startswith(("DOMAIN", "IP-")) for line in lines), url
    return lines


def domain_rules(config):
    for line in config.split("[Rule]")[1].splitlines():
        if line.startswith(("DOMAIN,", "DOMAIN-SUFFIX,", "DOMAIN-KEYWORD,", "DOMAIN-WILDCARD,")):
            yield tuple(line.split(",")[:3])
        elif line.startswith(("RULE-SET,", "DOMAIN-SET,")):
            kind, url, group = line.split(",")[:3]
            entries = rules_from(url)
            if kind == "DOMAIN-SET":
                # Keep the set at its original priority without scanning 100k rows per probe.
                yield kind, {x for x in entries if x and not x.startswith("#")}, group
                continue
            for entry in entries:
                if entry.startswith(("DOMAIN,", "DOMAIN-")):
                    mode, value = entry.split(",")[:2]
                    yield mode, value, group
        elif line.startswith("FINAL,"):
            yield "FINAL", "", line.split(",")[1]


def route(host, rules):
    for mode, value, group in rules:
        if mode == "DOMAIN-SET":
            labels = host.split(".")
            if host in value or any("." + ".".join(labels[i:]) in value for i in range(len(labels))):
                return group
            continue
        if (mode == "FINAL"
                or mode == "DOMAIN" and host == value
                or mode == "DOMAIN-SUFFIX" and (host == value or host.endswith("." + value))
                or mode == "DOMAIN-KEYWORD" and value in host
                or mode == "DOMAIN-WILDCARD" and fnmatch.fnmatchcase(host, value)):
            return group


def main():
    config = read_config("Main.conf", "true")
    assert config == read_config("Main_no_ipv6.conf", "false"), "Config variants diverged"
    patterns = {
        line.split("节点 =", 1)[0]: re.compile(line.split("policy-regex-filter=")[1])
        for line in config.splitlines() if "policy-regex-filter=" in line
    }
    # Each single-region example must match exactly one group.
    node_cases = {
        "美国": ["美国", "沪美", "US01", "节点-USA-02", "USWest-01", "usEast", "sing-box US01"],
        "香港": ["香港", "深港", "港01", "HK02", "HKIEPL-01"],
        "台湾": ["台湾", "TW01", "TWN-2", "TWIPLC"],
        "日本": ["日本", "JP01", "JPN-2", "JPNetflix", "sing-box 日本"],
        "新加坡": ["新加坡", "SG01", "SGP-2", "SGPremium", "Singapore 01", "新加坡港"],
        "韩国": ["韩国", "沪韩", "韓01", "KR02", "KOR-1", "KRNetflix"],
    }
    assert set(patterns) == set(node_cases)
    node_cases[None] = [
        "美化", "南美", "美国剩余流量", "AUS Sydney", "RUS Moscow", "RUSSIA",
        "机场港口", "新加坡港口测试流量", "BHK", "NETWORK", "JPG", "SGN", "韩语", "日韩", "UKRAINE",
        "South America Brazil", "LATIN-AMERICA", "Central America", "sing-box", "HKIEPLtest",
    ]
    for region, names in node_cases.items():
        for name in names:
            matches = {r for r, pattern in patterns.items() if pattern.search(name)}
            assert matches == ({region} if region else set()), (name, region, matches)

    networks = [ipaddress.ip_network(line.split(",")[1]) for line in config.splitlines()
                if line.startswith("IP-CIDR,") and line.endswith(",DIRECT,no-resolve")]
    for addr in ("100.64.0.1", "192.168.0.1", "127.0.0.1", "fc00::1", "fe80::1", "::1"):
        assert any(ipaddress.ip_address(addr) in net for net in networks), addr
    apple = (ROOT / "rules/Apple.list").read_text().splitlines()
    for line in apple:
        if line.startswith("IP-CIDR,"):
            assert line.endswith(",no-resolve"), line
            ipaddress.ip_network(line.split(",")[1])
        elif line and not line.startswith("#"):
            mode, host = line.split(",")
            assert mode in ("DOMAIN", "DOMAIN-SUFFIX") and "*" not in host, line
            assert host not in {"akadns.net", "digicert.com", "crashlytics.com", "edgekey.net"}, line
    rules = list(domain_rules(config))
    cases = {
        "DIRECT": """router.asus.com www.xiaohongshu.com sns-webpic-qc.xhscdn.com
            tieba.baidu.com dl.steam.ksyna.com client-update.queniuqe.com cdn.steamcontent.com dl.steam.clngaa.com
            nas.home.arpa example.ts.net www.mihoyo.com www.4399.cn www.4399.com www.hypergryph.com shanghaidisneyresort.com
            cdn.cloudfront-cn.net amzndns-cn.biz amzndns-cn.com amzndns-cn.net
            bilicomic.com missevan.com pokemon-unitepgame.com weixin.qq.com wechatos.net wechatpay.com kimi.com deepseek.com qwen.ai doubao.com ipip.net cip.cc ip138.com""".split()
            + [f"azchcdn{c}.com" for c in "abcdefghijklmnopqrs"],
        "游戏平台": ["store.steampowered.com", "www.xbox.com", "cloudsync-prod.s3.amazonaws.com",
                   "ubisoft-orbit-savegames.s3.amazonaws.com", "d1unuk07s6td74.cloudfront.net"],
        "Amazon": ["www.amazon.com", "example.s3.amazonaws.com", "example.cloudfront.net"],
        "哔哩哔哩": ["www.bilibiligame.cn"],
        "苹果服务": ["www.apple.com", "www.icloud.com", "www.icloud.com.cn",
                 "www.apple.jp", "www.icloud.de", "www.apple.co.uk", "www.apple.co.jp", "www.apple.de", "www.apple.com.cn",
                 "api.push.apple.com", "is1-ssl.mzstatic.com", "apps.apple.com", "appstore.com"],
        "谷歌服务": ["www.google.com"],
        "AI": ["aistudio.google.com", "chatgpt.com", "grok.x.com", "apple-relay.apple.com",
               "example.openai.azure.com", "cdn.openaimerge.com", "api.openai.com", "chatgpt-async-webps-prod-us-1.webpubsub.azure.com",
               "aicode.clients6.google.com", "alkalimakersuite-pa.clients.google.com",
               "antigravity.google.com", "antigravity.static.usercontent.goog", "colab.google.com",
               "api.anthropic.com", "grokusercontent.com", "ai.meta.com", "meta-ai-realtime.facebook.com",
               "kimi.ai", "moonshot.ai", "minimax.io"],
        "IP检测": """ip.istatmenus.app ip.skk.moe browserleaks.com browserleaks.net abc.dns4.browserleaks.net
            checkip.amazonaws.com checkip.global.api.aws checkip.pw dnsleaktest.com ifconfig.cc ifconfig.me ip-api.com ip.sb ipapi.is
            ipcheck.ing iphey.com ipify.org ipinfo.io iplark.com ipleak.net ippure.com
            ipqualityscore.com myip.la ping0.cc pixelscan.net scamalytics.com test-ipv6.com
            whatismyip.com whoer.net""".split(),
        "PROXY": ["github-cloud.s3.amazonaws.com", "github-production-release-asset-2e65be.s3.amazonaws.com",
                  "notopenai.example.org", "chatgpt-async-webps.example.org", "gspe1-ssl.ls.apple.com", "apple.example.org", "ipad.example.org", "aliyun.example.org", "101.226.129.example.org"],
    }
    for expected, hosts in cases.items():
        for host in hosts:
            actual = route(host, rules)
            assert actual == expected, (host, expected, actual)
    # Check all local domain entries, even when a broader upstream rule changes.
    for name, expected in [("Apple", "苹果服务"), ("AI", "AI")]:
        for line in (ROOT / f"rules/{name}.list").read_text().splitlines():
            if line.startswith(("DOMAIN,", "DOMAIN-SUFFIX,")):
                host = line.split(",")[1]
                actual = route(host, rules)
                assert actual == expected, (name, host, expected, actual)

    # Domestic comparison sites can be direct. No probe should use a service group.
    probes = {host for mode, host, group in rules
              if group == "IP检测" and mode in ("DOMAIN", "DOMAIN-SUFFIX")}
    for host in sorted(probes):
        actual = route(host, rules)
        assert actual in ("DIRECT", "IP检测"), (host, actual)
    print(f"Passed: both configs, node filters, {sum(map(len, cases.values()))} cases, "
          f"local AI and Apple domains, {len(probes)} probe domains")


if __name__ == "__main__":
    main()
