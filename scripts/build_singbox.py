"""Build four native sing-box subscriptions from the IPv4 Shadowrocket profile."""
import argparse
import hashlib
import ipaddress
import json
import re
import subprocess
import tempfile
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCAL = "https://raw.githubusercontent.com/felixtensor/shadowrocket-config/main/rules/"
UPSTREAM = "https://raw.githubusercontent.com/SynlenceLab/SynlenceRule/main/Rules/Shadowrocket/"
DIRECT = "https://raw.githubusercontent.com/Loyalsoldier/surge-rules/release/direct.txt"
FIELDS = {"DOMAIN": "domain", "DOMAIN-SUFFIX": "domain_suffix",
          "DOMAIN-KEYWORD": "domain_keyword", "DOMAIN-WILDCARD": "domain_regex"}


def download(url):
    return subprocess.check_output([
        "curl", "-fsSL", "--proto", "=https", "--retry", "3", "--retry-all-errors",
        "--max-time", "45", "--max-filesize", "16777216", url
    ]).decode("utf-8-sig")


def source(url):
    if url.startswith(LOCAL) and re.fullmatch(r"[\w-]+\.list", url[len(LOCAL):]):
        text = (ROOT / "rules" / url[len(LOCAL):]).read_text()
    elif url == DIRECT or url.startswith(UPSTREAM):
        text = download(url)
    else:
        raise ValueError(f"Unexpected rule source: {url}")
    rows = [s.strip() for s in text.splitlines() if s.strip() and not s.startswith(("#", ";"))]
    if not rows or (url == DIRECT and not {".cn", ".qq.com"}.issubset(rows)):
        raise ValueError(f"Empty or incomplete source: {url}")
    return rows


def prefixes(asn):
    if not asn.isdigit():
        raise ValueError(f"Invalid ASN: {asn}")
    url = "https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS" + asn
    data = json.loads(download(url))["data"]
    routes = [item["prefix"] for item in data["prefixes"] if ":" not in item["prefix"]]
    if not routes or any(ipaddress.ip_network(x).prefixlen == 0 for x in routes):
        raise ValueError(f"Invalid IPv4 announcement list for AS{asn}")
    return routes


def expand(config):
    policies = {"DIRECT": "direct", "PROXY": "proxy"}
    for name, default in re.findall(r"^([^=\n]+) = select,.*policy-select-name=(\w+)$",
                                    config, re.M):
        policies[name.strip()] = policies[default]
    lines = [s.strip().split(",") for s in config.split("[Rule]")[1].splitlines()
             if s.strip() and not s.lstrip().startswith(("#", ";"))]
    # Leave these two fallbacks on the router, after the subscriptions.
    if lines[-2:] != [["GEOIP", "CN", "DIRECT", "no-resolve"], ["FINAL", "PROXY"]]:
        raise ValueError("Review router fallbacks before publishing")
    urls = sorted({row[1] for row in lines if row[0] in ("RULE-SET", "DOMAIN-SET")})
    with ThreadPoolExecutor(5) as pool:
        sources = dict(zip(urls, pool.map(source, urls)))
    for host in re.search(r"^skip-proxy = (.+)$", config, re.M)[1].split(","):
        host = host.strip()
        if "/" not in host:
            yield "DOMAIN-SUFFIX" if host.startswith("*.") else "DOMAIN", host.removeprefix("*."), "direct"
    for kind, value, group, *options in lines[:-2]:
        if options not in ([], ["no-resolve"]):
            raise ValueError(f"Unexpected rule options: {options}")
        target = policies[group]
        if kind == "DOMAIN-SET":
            for row in sources[value]:
                yield "DOMAIN-SUFFIX" if row.startswith(".") else "DOMAIN", row.lstrip("."), target
        elif kind == "RULE-SET":
            for row in sources[value]:
                mode, entry, *_ = row.split(",")
                yield mode, entry, target
        else:
            yield kind, value, target


def group_rules(entries):
    blocks = {"domain": [], "ip": []}
    skipped = Counter()
    asns = sorted({value for kind, value, _ in entries if kind == "IP-ASN"})
    with ThreadPoolExecutor(3) as pool:
        networks = dict(zip(asns, pool.map(prefixes, asns)))
    for kind, value, target in entries:
        if kind in ("USER-AGENT", "URL-REGEX"):
            skipped[kind] += 1
            continue
        if kind in ("IP-CIDR", "IP-CIDR6", "IP-ASN"):
            if kind == "IP-ASN":
                values = networks[value]
            else:
                net = ipaddress.ip_network(value, strict=False)
                if net.version == 6:
                    continue
                if not net.prefixlen:
                    raise ValueError("Refusing catch-all network")
                values = [str(net)]
            bucket, field = blocks["ip"], "ip_cidr"
        else:
            bucket, field = blocks["domain"], FIELDS[kind]
            value = value.strip().lower()
            if not value or re.search(r"[\s,<>/]", value):
                raise ValueError(f"Invalid domain entry: {value!r}")
            if kind == "DOMAIN-WILDCARD":
                value = "^" + re.escape(value).replace(r"\*", ".*").replace(r"\?", ".") + "$"
            elif kind != "DOMAIN-KEYWORD":
                value = value.encode("idna").decode("ascii")
            values = [value]
        if not bucket or bucket[-1][0] != target:
            bucket.append((target, defaultdict(set)))
        bucket[-1][1][field].update(values)
    print("Skipped client-only rules:", dict(skipped))
    return blocks


def decision(blocks, target):
    """Fold first-match rules backwards. An unmatched input belongs to neither set."""
    result = None
    for action, fields in reversed(blocks):
        match = {key: sorted(values) for key, values in sorted(fields.items())}
        if result is None:
            if action == target:
                result = match
            continue
        if action != target:
            match["invert"] = True
        result = {"type": "logical", "mode": "or" if action == target else "and",
                  "rules": [match, result]}
    if result is None:
        raise ValueError(f"Empty {target} subscription")
    return {"version": 3, "rules": [result]}


def build(output):
    config = (ROOT / "Main_no_ipv6.conf").read_text()
    blocks = group_rules(list(expand(config)))
    manifest = {"version": 1, "rules": []}
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        for kind, groups in blocks.items():
            for target in ("direct", "proxy"):
                src = stage / f"{target}-{kind}.json"
                src.write_text(json.dumps(decision(groups, target), ensure_ascii=False))
                binary = src.with_suffix(".srs")
                subprocess.run(["sing-box", "rule-set", "compile", "-o", binary, src], check=True)
                manifest["rules"].append({"file": binary.name, "match": kind, "action": target,
                                          "sha256": hashlib.sha256(binary.read_bytes()).hexdigest()})
        output.mkdir(parents=True, exist_ok=True)
        for binary in stage.glob("*.srs"):
            (output / binary.name).write_bytes(binary.read_bytes())
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
