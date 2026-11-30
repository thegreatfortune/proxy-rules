#!/usr/bin/env python3
"""Extract Shadowrocket DOMAIN-SUFFIX rules per app from iOS App Privacy Report (.ndjson)."""

import argparse
import glob
import json
import os
import sys
from collections import defaultdict

MULTI_PART_TLDS = {
    "com.cn", "net.cn", "org.cn", "gov.cn", "edu.cn",
    "com.hk", "org.hk", "net.hk", "gov.hk", "edu.hk",
    "com.tw", "org.tw", "net.tw", "gov.tw",
    "com.sg", "org.sg", "net.sg", "gov.sg",
    "co.uk", "org.uk", "ac.uk", "gov.uk",
    "co.jp", "ne.jp", "or.jp", "go.jp",
    "com.au", "net.au", "org.au",
    "co.kr", "or.kr", "com.br", "com.my",
}

THIRD_PARTY_SDKS = {
    # Apple
    "apple.com", "icloud.com", "mzstatic.com", "aaplimg.com", "cdn-apple.com",
    # Google / Firebase / Analytics
    "google.com", "googleapis.com", "gstatic.com", "googleusercontent.com",
    "google-analytics.com", "googletagmanager.com", "googlesyndication.com",
    "doubleclick.net", "app-measurement.com", "crashlytics.com",
    "firebaseio.com", "gvt1.com", "gvt2.com",
    # Meta / Attribution / Telemetry
    "facebook.com", "fbcdn.net", "appsflyer.com", "appsflyersdk.com",
    "adjust.com", "branch.io", "braze.com", "amplitude.com", "mixpanel.com",
    "segment.io", "segment.com", "sentry.io", "datadoghq.com",
    "bugsnag.com", "newrelic.com", "onetrust.com", "cookielaw.org",
    # CN Push / Analytics
    "jpush.cn", "jiguang.cn", "umeng.com", "umengcloud.com",
    "getui.com", "igexin.com", "sensorsdata.cn", "growingio.com",
    "talkingdata.com",
}


def root_domain(host: str) -> str:
    host = host.strip().lower().rstrip(".")
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    if ".".join(parts[-2:]) in MULTI_PART_TLDS and len(parts) >= 3:
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def resolve_input_file(path_arg: str | None) -> str:
    if path_arg:
        return os.path.expanduser(path_arg)
    files = sorted(
        glob.glob(os.path.expanduser("~/Downloads/App_Privacy_Report_*.ndjson"))
    )
    if not files:
        sys.exit("No App_Privacy_Report_*.ndjson found in ~/Downloads")
    return files[-1]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate Shadowrocket DOMAIN-SUFFIX rules from iOS App Privacy Report."
    )
    parser.add_argument(
        "file",
        nargs="?",
        help="Path to App_Privacy_Report_*.ndjson (default: latest in ~/Downloads)",
    )
    parser.add_argument(
        "--app",
        help="Only show apps whose bundleID contains this keyword (case-insensitive)",
    )
    parser.add_argument(
        "--detail",
        action="store_true",
        help="Also print original subdomains under each root domain",
    )
    args = parser.parse_args()

    path = resolve_input_file(args.file)
    apps = defaultdict(lambda: {"roots": defaultdict(set), "ips": set()})

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            obj = json.loads(line)
            if obj.get("type") != "networkActivity":
                continue
            bid = obj.get("bundleID", "unknown")
            dom = obj.get("domain", "").strip()
            if not dom:
                continue
            if obj.get("domainClassification") == 2:
                apps[bid]["ips"].add(dom)
            else:
                apps[bid]["roots"][root_domain(dom)].add(dom)

    print(f"# Source: {os.path.basename(path)}\n")

    for bid, data in sorted(apps.items(), key=lambda x: -len(x[1]["roots"])):
        if args.app and args.app.lower() not in bid.lower():
            continue

        core_roots = sorted(r for r in data["roots"] if r not in THIRD_PARTY_SDKS)
        sdk_roots = sorted(r for r in data["roots"] if r in THIRD_PARTY_SDKS)
        ips = sorted(data["ips"])

        print(f"# === {bid} ===")
        if core_roots:
            for r in core_roots:
                print(f"DOMAIN-SUFFIX,{r}")
                if args.detail:
                    subs = ", ".join(sorted(data["roots"][r]))
                    print(f"#   subdomains: {subs}")
        else:
            print("# (无非第三方核心域名)")

        if sdk_roots:
            print(f"# [第三方 SDK（一般不加）]: {', '.join(sdk_roots)}")
        if ips:
            print(f"# [直连 IP]: {', '.join(ips)}")
        print()


if __name__ == "__main__":
    main()
