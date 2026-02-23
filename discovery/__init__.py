"""Zero-config discovery: crawl .well-known/fairad.json and register merchants."""

from discovery.crawler import DiscoveryCrawler, crawl_domain, load_directory, save_directory

__all__ = ["DiscoveryCrawler", "crawl_domain", "load_directory", "save_directory"]
