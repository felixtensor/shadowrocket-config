"""Build four native sing-box subscriptions from the IPv4 Shadowrocket profile."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from ipaddress import ip_network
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


def fetch_all(fetch, keys):
    keys = sorted(set(keys))
    with ThreadPoolExecutor(5) as pool:
        return dict(zip(keys, pool.map(fetch, keys)))


def rows(text):
    return [s for s in map(str.strip, text.splitlines())
            if s and not s.startswith(("#", ";", "USER-AGENT,", "URL-REGEX,"))]


def source(url):
    if url.startswith(LOCAL) and re.fullmatch(r"[\w-]+\.list", url[len(LOCAL):]):
        text = (ROOT / "rules" / url[len(LOCAL):]).read_text()
    elif url == DIRECT or url.startswith(UPSTREAM):
        text = download(url)
    else:
        raise ValueError(f"Unexpected rule source: {url}")
    entries = rows(text)
    if not entries or (url == DIRECT and not {".cn", ".qq.com"}.issubset(entries)):
        raise ValueError(f"Empty or incomplete source: {url}")
    return entries


def prefixes(asn):
    if not asn.isdigit():
        raise ValueError(f"Invalid ASN: {asn}")
    url = "https://stat.ripe.net/data/announced-prefixes/data.json?resource=AS" + asn
    data = json.loads(download(url))["data"]
    routes = [item["prefix"] for item in data["prefixes"] if ":" not in item["prefix"]]
    if not routes:
        raise ValueError(f"Invalid IPv4 announcement list for AS{asn}")
    return routes


def parse_rule(line):
    return [part.strip() for part in line.removesuffix(",no-resolve").split(",")]


def expand(config):
    policies = {"DIRECT": "direct", "PROXY": "proxy"}
    for name, default in re.findall(r"^([^=\n]+) = select,.*policy-select-name=(\w+)$",
                                    config, re.M):
        policies[name.strip()] = policies[default]
    lines = rows(config.split("[Rule]")[1])
    # Leave these two fallbacks on the router, after the subscriptions.
    if lines[-2:] != ["GEOIP,CN,DIRECT,no-resolve", "FINAL,PROXY"]:
        raise ValueError("Review router fallbacks before publishing")
    rules = [parse_rule(line) for line in lines[:-2]]
    sources = fetch_all(source, (v for k, v, _ in rules if k in ("RULE-SET", "DOMAIN-SET")))
    for host in re.search(r"^skip-proxy = (.+)$", config, re.M)[1].split(","):
        host = host.strip()
        kind = "DOMAIN-SUFFIX" if host.startswith("*.") else "DOMAIN"
        yield "IP-CIDR" if "/" in host else kind, host.removeprefix("*."), "direct"
    for kind, value, group in rules:
        target = policies[group]
        if kind == "DOMAIN-SET":
            for row in sources[value]:
                yield "DOMAIN-SUFFIX" if row.startswith(".") else "DOMAIN", row.lstrip("."), target
        elif kind == "RULE-SET":
            for row in sources[value]:
                mode, entry = parse_rule(row)
                yield mode, entry, target
        else:
            yield kind, value, target


def domain_field(kind, value):
    value = value.strip().lower()
    if not value.strip("*?.") or re.search(r"[\s,<>/]", value):
        raise ValueError(f"Invalid domain entry: {value!r}")
    if kind == "DOMAIN-WILDCARD":
        value = "^" + re.escape(value).replace(r"\*", ".*").replace(r"\?", ".") + "$"
    elif kind != "DOMAIN-KEYWORD":
        value = value.encode("idna").decode("ascii")
    return FIELDS[kind], value


def group_rules(entries):
    """Coalesce adjacent rules only within the same address family and policy."""
    blocks = {"domain": [], "ip": []}
    networks = fetch_all(prefixes, (v for k, v, _ in entries if k == "IP-ASN"))
    for kind, value, target in entries:
        if kind in ("IP-CIDR", "IP-CIDR6", "IP-ASN"):
            bucket, field = blocks["ip"], "ip_cidr"
            routes = networks[value] if kind == "IP-ASN" else [value]
            values = {str(net) for v in routes if (net := ip_network(v, strict=False)).version == 4}
            if "0.0.0.0/0" in values:
                raise ValueError("Refusing catch-all network")
            if not values:
                continue
        else:
            bucket = blocks["domain"]
            field, domain = domain_field(kind, value)
            values = {domain}
        if not bucket or bucket[-1][0] != target:
            bucket.append((target, defaultdict(set)))
        bucket[-1][1][field].update(values)
    return blocks


def decision(blocks, target):
    """Earlier matches either select this target or veto all later matches."""
    result = None
    for action, fields in reversed(blocks):
        match = {k: sorted(v) for k, v in sorted(fields.items())}
        if action == target:
            result = match if result is None else {
                "type": "logical", "mode": "or", "rules": [match, result]}
        elif result is not None:
            match["invert"] = True
            result = {"type": "logical", "mode": "and", "rules": [match, result]}
    if result is None:
        raise ValueError(f"Empty {target} subscription")
    return {"version": 3, "rules": [result]}


def build(output):
    config = (ROOT / "Main_no_ipv6.conf").read_text()
    blocks = group_rules(list(expand(config)))
    manifest = {"version": 1, "rules": []}
    output.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        stage = Path(tmp)
        for kind, groups in blocks.items():
            for target in ("direct", "proxy"):
                binary = stage / f"{target}-{kind}.srs"
                subprocess.run(["sing-box", "rule-set", "compile", "-o", binary, "stdin"],
                               input=json.dumps(decision(groups, target)), text=True, check=True)
                manifest["rules"].append({"file": binary.name, "match": kind, "action": target,
                                          "sha256": hashlib.sha256(binary.read_bytes()).hexdigest()})
        for binary in stage.glob("*.srs"):
            binary.replace(output / binary.name)
        (output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build(parser.parse_args().output)
