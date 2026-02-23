#!/usr/bin/env python3
"""Example: run the FairAd Discovery Crawler on one or more domains."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from discovery import DiscoveryCrawler


def main():
    crawler = DiscoveryCrawler()
    domains = sys.argv[1:] or ["example.com"]
    for domain in domains:
        ok = crawler.discover(domain)
        print(f"{domain}: {'registered' if ok else 'no manifest or invalid'}")
    print("Directory:", crawler.list_merchants())


if __name__ == "__main__":
    main()
