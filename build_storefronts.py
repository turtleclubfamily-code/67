#!/usr/bin/env python3
"""Generate per-build copies of storefront 3 (sf3-<build>.json).

Usage:  python build_storefronts.py            (run from this folder)

Reads  sf3.json (legacy catalog), sf3-2025.json (modern catalog), build-compat.json
Writes sf3-<build>.json for every build in the manifest, plus build-report.txt.
The source catalogs are never modified. Every output item is an unmodified copy of a
source item, so PurchasableItemId values keep the meaning they have in their base file.

How an item gets a release-date estimate (modern catalog):
  1. its own NewUntil, if it has one (NewUntil >= release date, so this is conservative);
  2. otherwise the median NewUntil of the 12 nearest dated items by GiftDropId
     (GiftDropId grows with creation time, but it is noisy - see README).
An item is shown to a build only if estimate <= build date - margin_days.
Legacy-catalog items inherit the estimate of the modern item with the same desc.
"""
import base64, bisect, datetime as dt, json, os, re, uuid
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
P = lambda s: dt.date.fromisoformat(s[:10])


def load(name):
    with open(os.path.join(HERE, name), encoding="utf-8", newline="") as f:
        return json.load(f)


def save(name, obj):
    with open(os.path.join(HERE, name), "w", encoding="utf-8", newline="") as f:
        f.write(json.dumps(obj, indent="\t", ensure_ascii=False) + "\n")


GUID = re.compile(r"[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}")
B64 = re.compile(r"[A-Za-z0-9_-]{22}")


def norm(seg):
    """Descs mix hyphenated guids and 22-char base64url (.NET Guid byte order)."""
    seg = (seg or "").strip()
    if GUID.fullmatch(seg):
        return seg.lower()
    if B64.fullmatch(seg):
        try:
            return str(uuid.UUID(bytes_le=base64.urlsafe_b64decode(seg + "==")))
        except Exception:
            pass
    return seg


def item_key(item):
    g = item["GiftDrop"]
    if g.get("AvatarItemDesc"):
        parts = (g["AvatarItemDesc"].split(",") + ["", "", ""])[:3]
        return ("avatar",) + tuple(norm(p) for p in parts)
    if g.get("ConsumableItemDesc"):
        return ("consumable", norm(g["ConsumableItemDesc"]))
    if g.get("EquipmentPrefabName"):
        return ("equip", g["EquipmentPrefabName"], g.get("EquipmentModificationGuid") or "")
    return ("name", g.get("FriendlyName") or "")


def kind(item):
    return item_key(item)[0]


def is_full_body(item):
    return "full body" in (item["GiftDrop"].get("FriendlyName") or "").lower()


class DateModel:
    """Release-date estimates for the modern catalog."""

    def __init__(self, items, k=12):
        self.k = k
        self.dated = sorted((i["GiftDrop"]["GiftDropId"], P(i["NewUntil"])) for i in items if i.get("NewUntil"))
        self.gds = [d[0] for d in self.dated]

    def estimate(self, item):
        if item.get("NewUntil"):
            return P(item["NewUntil"])
        gd = item["GiftDrop"]["GiftDropId"]
        idx = bisect.bisect_left(self.gds, gd)
        win = sorted(d[1] for d in self.dated[max(0, idx - self.k): idx + self.k])
        return win[len(win) // 2]


def main():
    cfg = load("build-compat.json")
    margin = dt.timedelta(days=cfg["margin_days"])
    catalogs = {n: load(n) for n in {b["base"] for b in cfg["builds"].values()}}
    modern = catalogs.get("sf3-2025.json") or load("sf3-2025.json")
    model = DateModel(modern["StoreItems"])

    # key -> latest estimate over all modern items with that key (latest = most conservative)
    key_est = {}
    for it in modern["StoreItems"]:
        k, e = item_key(it), model.estimate(it)
        key_est[k] = max(e, key_est.get(k, e))

    report = []
    for build, b in cfg["builds"].items():
        cutoff = P(b["date"]) - margin
        base = catalogs[b["base"]]
        exclude = set(b.get("exclude_purchasable_ids", []))
        force = set(b.get("include_purchasable_ids", []))
        is_modern = b["base"] == "sf3-2025.json"
        keep, why = [], Counter()
        for it in base["StoreItems"]:
            pid = it["PurchasableItemId"]
            if pid in exclude:
                why["excluded by override"] += 1
                continue
            if pid in force:
                keep.append(it); why["kept by override"] += 1
                continue
            if not is_modern and is_full_body(it):
                why["full-body item (not in old builds)"] += 1
                continue
            est = model.estimate(it) if is_modern else key_est.get(item_key(it))
            if est is None:  # legacy item with no modern twin -> undated
                if b.get("include_undated_legacy_only", False):
                    keep.append(it); why["kept: undated legacy-only"] += 1
                else:
                    why["dropped: undated legacy-only"] += 1
                continue
            if est <= cutoff:
                keep.append(it)
            else:
                why["dropped: newer than build"] += 1
        out = dict(base)
        out["StoreItems"] = keep
        fname = f"sf3-{build}.json"
        save(fname, out)
        kinds = Counter(kind(i) for i in keep)
        report.append(f"{build}  ({b['date']}, base {b['base']}, cutoff {cutoff})\n"
                      f"  {len(keep)} of {len(base['StoreItems'])} items kept -> {fname}\n"
                      f"  kept by type: {dict(kinds)}\n"
                      f"  decisions: {dict(why)}\n")
    text = "\n".join(report)
    with open(os.path.join(HERE, "build-report.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    print(text)


if __name__ == "__main__":
    main()
