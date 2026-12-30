"""Exercise compiled subscriptions, including exceptions ahead of broad suffixes."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def matches(path, value):
    proc = subprocess.run(["sing-box", "rule-set", "match", "-f", "binary", path, value],
                          capture_output=True, text=True, check=True)
    # sing-box returns status 0 for both a hit and a miss.
    return "match rules." in proc.stdout + proc.stderr


def check(directory):
    manifest = json.loads((directory / "manifest.json").read_text())
    files = {}
    for rule in manifest["rules"]:
        path = directory / rule["file"]
        assert hashlib.sha256(path.read_bytes()).hexdigest() == rule["sha256"], path
        files[rule["match"], rule["action"]] = path
    cases = {
        "domain": {
            "direct": ["www.apple.com", "www.icloud.com", "dl.steam.clngaa.com",
                       "www.bilibiligame.cn", "www.qq.com", "nas.home.arpa", "example.invalid", "deepseek.com"],
            "proxy": ["gspe1-ssl.ls.apple.com", "apple-relay.apple.com", "chatgpt.com",
                      "chatgpt-async-webps-prod-us-1.webpubsub.azure.com", "checkip.amazonaws.com",
                      "store.steampowered.com", "www.google.com", "browserleaks.com"],
            "none": ["notopenai.example.org", "apple.example.org"],
        },
        "ip": {"direct": ["192.168.1.1", "100.64.0.1", "17.1.2.3"],
               "proxy": ["24.199.123.28"], "none": ["::1"]},
    }
    for kind, targets in cases.items():
        for expected, samples in targets.items():
            for value in samples:
                hits = [a for a in ("direct", "proxy") if matches(files[kind, a], value)]
                assert hits == ([] if expected == "none" else [expected]), (value, hits, expected)
    print("Passed: subscription checksums and routing probes")


if __name__ == "__main__":
    check(Path(sys.argv[1]))
