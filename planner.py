#!/usr/bin/env python3
"""Plan non-conflicting ports and subnets for multiple independent VPN sets."""
import argparse
import ipaddress
import json
import sys

DATA_START = 900
DATA_END = 949
MGMT_START = 951
MGMT_END = 999


def plan_sets(count, base="10.10.70.0/24", vpn_base=910, frp_base=920,
              frp_proxy_count=5, ui_base=951, mgmt_base=953, dash_base=955,
              legacy=False):
    base_net = ipaddress.ip_network(base, strict=False)
    start = 1 if legacy else 0
    rows = []
    if legacy:
        rows.append(dict(name="legacy", subnet=str(base_net), vpn_udp=1194,
                         frp_bind=None, frp_proxies=[], ui=None, mgmt=None,
                         dashboard=None))
    for i in range(count):
        subnet = ipaddress.ip_network(
            (int(base_net.network_address) + (start + i) * 256, base_net.prefixlen))
        frp_bind = frp_base + i * 10
        rows.append(dict(
            name=chr(ord('A') + i),
            subnet=str(subnet),
            vpn_udp=vpn_base + i,
            frp_bind=frp_bind,
            frp_proxies=list(range(frp_bind + 1, frp_bind + 1 + frp_proxy_count)),
            ui=ui_base + i,
            mgmt=mgmt_base + i,
            dashboard=dash_base + i,
        ))
    return rows


def collect_ports(rows):
    seen = {}
    conflicts = []
    for r in rows:
        ports = []
        for key in ("vpn_udp", "frp_bind", "ui", "mgmt", "dashboard"):
            if r.get(key):
                ports.append((key, r[key]))
        for p in r.get("frp_proxies", []):
            ports.append(("frp_proxy", p))
        for key, port in ports:
            if port in seen:
                conflicts.append(
                    "port %d used by both %s/%s and %s/%s" %
                    (port, seen[port][0], seen[port][1], r["name"], key))
            else:
                seen[port] = (r["name"], key)
            if DATA_START <= port <= DATA_END:
                continue
            if MGMT_START <= port <= MGMT_END:
                continue
            if port == 1194:
                continue
            conflicts.append("port %d (%s/%s) outside planned ranges" %
                             (port, r["name"], key))
    return conflicts


def collect_subnet_conflicts(rows):
    nets = [(r["name"], ipaddress.ip_network(r["subnet"])) for r in rows]
    conflicts = []
    for i in range(len(nets)):
        for j in range(i + 1, len(nets)):
            if nets[i][1].overlaps(nets[j][1]):
                conflicts.append("subnet overlap: %s and %s" %
                                 (nets[i][0], nets[j][0]))
    return conflicts


def render_table(rows):
    head = ("Set", "Subnet", "VPN/UDP", "FRP bind", "FRP proxies",
            "UI", "Mgmt", "Dashboard")
    print("%-8s %-18s %-8s %-9s %-14s %-5s %-5s %-9s" % head)
    for r in rows:
        proxies = ("%d-%d" % (r["frp_proxies"][0], r["frp_proxies"][-1])
                   if r["frp_proxies"] else "-")
        print("%-8s %-18s %-8s %-9s %-14s %-5s %-5s %-9s" % (
            r["name"], r["subnet"], r.get("vpn_udp") or "-",
            r.get("frp_bind") or "-", proxies,
            r.get("ui") or "-", r.get("mgmt") or "-",
            r.get("dashboard") or "-"))


def load_rows(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data.get("sets", data if isinstance(data, list) else [])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sets", type=int, default=2, help="number of new sets")
    ap.add_argument("--base", default="10.10.70.0/24")
    ap.add_argument("--legacy", action="store_true", help="include a legacy set")
    ap.add_argument("--check", metavar="FILE", help="validate an existing plan JSON")
    ap.add_argument("--json", action="store_true", help="output JSON")
    args = ap.parse_args()

    if args.check:
        rows = load_rows(args.check)
    else:
        rows = plan_sets(args.sets, base=args.base, legacy=args.legacy)

    conflicts = collect_ports(rows) + collect_subnet_conflicts(rows)
    if args.json:
        print(json.dumps(dict(sets=rows, conflicts=conflicts),
                         ensure_ascii=False, indent=2))
    else:
        render_table(rows)
        if conflicts:
            print("\nCONFLICTS:")
            for c in conflicts:
                print("  - " + c)
        else:
            print("\nOK: no port or subnet conflicts")
    return 1 if conflicts else 0


if __name__ == "__main__":
    sys.exit(main())
