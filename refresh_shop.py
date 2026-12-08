#!/usr/bin/env python3
"""Builds shop.json for the Hoop Stub app from the Impact partner catalog.

Reads two environment variables (never commit them):
  IMPACT_ACCOUNT_SID   your Impact account SID
  IMPACT_AUTH_TOKEN    your Impact auth token

Usage:
  python3 refresh_shop.py                 # writes ./shop.json
  python3 refresh_shop.py --sample FILE   # build from a saved API response (no network, for testing)
"""
import argparse, base64, json, os, re, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone

API = "https://api.impact.com"
PER_TEAM = 12          # items kept per team
PAGE_SIZE = 100
MAX_PAGES = 15         # per search keyword

# ESPN scoreboard abbreviations used by the app -> words that identify the team in a product name
TEAMS = {
    "ATL": ["Atlanta Dream"], "CHI": ["Chicago Sky"], "CON": ["Connecticut Sun"],
    "DAL": ["Dallas Wings"], "GS": ["Golden State Valkyries"], "IND": ["Indiana Fever"],
    "LV": ["Las Vegas Aces"], "LA": ["Los Angeles Sparks"], "MIN": ["Minnesota Lynx"],
    "NY": ["New York Liberty"], "PHX": ["Phoenix Mercury"], "POR": ["Portland Fire"],
    "SEA": ["Seattle Storm"], "TOR": ["Toronto Tempo"], "WSH": ["Washington Mystics"],
}


def get(path, params, sid, token):
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={
        "Accept": "application/json",
        "Authorization": "Basic " + base64.b64encode(f"{sid}:{token}".encode()).decode(),
    })
    for attempt in range(4):
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503) and attempt < 3:
                time.sleep(5 * (attempt + 1)); continue
            print(f"HTTP {e.code}: {e.read()[:300]!r}", file=sys.stderr)
            raise


def fetch_items(sid, token):
    items = []
    for team, names in TEAMS.items():
        for name in names:
            for page in range(1, MAX_PAGES + 1):
                data = get(f"/Mediapartners/{sid}/Catalogs/ItemSearch",
                           {"Keyword": name, "PageSize": PAGE_SIZE, "Page": page}, sid, token)
                batch = data.get("Items", [])
                items += batch
                if len(batch) < PAGE_SIZE:
                    break
    return items


def team_of(name):
    for abbr, names in TEAMS.items():
        if any(n.lower() in name.lower() for n in names):
            return abbr
    return None


def to_float(v):
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def build(raw):
    seen, by_team = set(), {}
    for it in raw:
        name = (it.get("Name") or "").strip()
        if "fanatics" not in (it.get("CampaignName") or "").lower() and "fanatics" not in (it.get("Manufacturer") or "").lower():
            continue
        if it.get("Currency") != "USD" or it.get("StockAvailability") == "OutOfStock":
            continue
        if not (it.get("Url") and it.get("ImageUrl") and to_float(it.get("CurrentPrice"))):
            continue
        team = team_of(name)
        if not team or "wnba" not in name.lower():
            continue
        key = re.sub(r"\W+", " ", name.lower())
        if key in seen:
            continue
        seen.add(key)
        orig = to_float(it.get("OriginalPrice"))
        price = to_float(it["CurrentPrice"])
        by_team.setdefault(team, []).append({
            "id": it.get("Id") or it.get("CatalogItemId"),
            "team": team,
            "name": name,
            "image": it["ImageUrl"],
            "price": price,
            "originalPrice": orig if orig and orig > price else None,
            "url": it["Url"],
        })
    out = []
    for team, lst in by_team.items():
        # sale items first, then cheapest first; keep a manageable number per team
        lst.sort(key=lambda x: (x["originalPrice"] is None, x["price"]))
        out += lst[:PER_TEAM]
    return {"updated": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "items": out}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sample")
    ap.add_argument("--out", default="shop.json")
    a = ap.parse_args()
    if a.sample:
        raw = json.load(open(a.sample))["Items"]
    else:
        sid, token = (os.environ.get("IMPACT_ACCOUNT_SID") or "").strip(), (os.environ.get("IMPACT_AUTH_TOKEN") or "").strip()
        print(f"credential lengths: sid={len(sid)} token={len(token)}", file=sys.stderr)
        # Shape checks only; never prints the values themselves.
        print(f"checks: same_value={sid == token} sid_starts_IR={sid.startswith('IR')} "
              f"token_starts_IR={token.startswith('IR')} token_has_url={'://' in token or '.com' in token}", file=sys.stderr)
        if not sid or not token:
            sys.exit("Set IMPACT_ACCOUNT_SID and IMPACT_AUTH_TOKEN")
        raw = fetch_items(sid, token)
    shop = build(raw)
    if not shop["items"]:
        sys.exit("No items found; leaving the previous shop.json in place")
    json.dump(shop, open(a.out, "w"), indent=1)
    print(f"Wrote {len(shop['items'])} items for {len({i['team'] for i in shop['items']})} teams to {a.out}")


if __name__ == "__main__":
    main()
