#!/usr/bin/env python3
"""Geocode amateur radio callsigns.

Reads callsigns (one per line, CSV; the first column is used) from STDIN,
looks up each station's address on callook.info, geocodes the address with
the US Census Geocoder, and writes "callsign,latitude,longitude" rows to
STDOUT with no header. If a step fails, latitude and longitude are "N/A".
"""

import csv
import json
import sys
import urllib.parse
import urllib.request

CALLOOK_URL = "https://callook.info/{}/json"
CENSUS_URL = "https://geocoding.geo.census.gov/geocoder/locations/onelineaddress"
USER_AGENT = "callsign-geocoder/1.0"
TIMEOUT = 30


def fetch_json(url):
    """GET a URL and decode the JSON response."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.load(resp)


def lookup_address(callsign):
    """Return the station's one-line address from callook.info, or None."""
    data = fetch_json(CALLOOK_URL.format(urllib.parse.quote(callsign)))
    if data.get("status") != "VALID":
        return None
    addr = data.get("address") or {}
    parts = [addr.get("line1", "").strip(), addr.get("line2", "").strip()]
    parts = [p for p in parts if p]
    return ", ".join(parts) if parts else None


def geocode(address):
    """Return (latitude, longitude) for an address via the Census API, or None."""
    query = urllib.parse.urlencode({
        "address": address,
        "benchmark": "Public_AR_Current",
        "format": "json",
    })
    data = fetch_json(f"{CENSUS_URL}?{query}")
    matches = data.get("result", {}).get("addressMatches", [])
    if not matches:
        return None
    coords = matches[0]["coordinates"]
    return coords["y"], coords["x"]


def process(callsign):
    """Return (latitude, longitude) for a callsign, or ("N/A", "N/A")."""
    try:
        address = lookup_address(callsign)
        if address:
            result = geocode(address)
            if result:
                return result
    except Exception as exc:  # network, HTTP, or malformed-response errors
        print(f"{callsign}: {exc}", file=sys.stderr)
    return "N/A", "N/A"


def main():
    writer = csv.writer(sys.stdout, lineterminator="\n")
    for row in csv.reader(sys.stdin):
        if not row or not row[0].strip():
            continue
        callsign = row[0].strip().upper()
        lat, lon = process(callsign)
        writer.writerow([callsign, lat, lon])
        sys.stdout.flush()


if __name__ == "__main__":
    main()
