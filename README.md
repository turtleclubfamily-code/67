# Per-build clothing store (storefront 3)

Four new files, one per build. Your original files are untouched.

| Build | File | Items | Based on |
|---|---|---|---|
| 20230414 | `sf3-20230414.json` | 1,738 | `sf3.json` |
| 20240105 | `sf3-20240105.json` | 2,466 | `sf3.json` |
| 20250718.01 | `sf3-20250718.01.json` | 2,985 | `sf3-2025.json` |
| 20260323.14 | `sf3-20260323.14.json` | 3,541 | `sf3-2025.json` |

Each file is a subset of its base file with items copied unchanged. `PurchasableItemId` values keep
the meaning they already had, so purchases and inventory still resolve against the base file.

## Hooking it up (server side)

Your server code wasn't in the zip, so this part isn't wired in. `pick-storefront.js` is a tested
drop-in: give it the storefront id and the JWT `ver` claim and it returns the filename. A client on
a build between two listed builds gets the newest list at or below it. Missing/garbled `ver` falls
back to `sf3-2025.json`. Other storefronts (`sf1`, `sf2`, `sf300`...) are unchanged.

## How items were assigned (these are estimates)

There is no per-build "shipped items" list in the zip, so compatibility is inferred from release
dates. Rule: an item is shown only if its estimated release date is at least 14 days before the build date.

- **Date source:** the item's own `NewUntil` where it has one (~640 items); otherwise the median of
  the 12 nearest dated items by `GiftDropId`. `GiftDropId` follows release order loosely, so
  undated estimates can be off by months in the middle ranges.
- **Old builds** (2023, 2024) use `sf3.json`; its IDs are a different numbering from `sf3-2025.json`,
  so legacy items borrow the date of the modern item with the same desc GUIDs (1,953 matches).
- **709 legacy-only items** (no modern twin, so no date) go to `20240105` only, not `20230414`. This
  is a judgment call.
- **Full-body items** are removed from old builds.
- **New builds:** `20250718.01` drops ~557 items dated after July 2025 (late-2025 clothing, the
  1,000,000+ equipment skins). `20260323.14` keeps everything except one item dated April 2026.

## Fixing individual items

Edit `build-compat.json` (`exclude_purchasable_ids` / `include_purchasable_ids` per build), then run
`python build_storefronts.py`. It rewrites the four files and `build-report.txt`.

For exact answers, log which descs a build actually renders and put the bad ones in
`exclude_purchasable_ids`. The skills repo notes that an unsupported built-in desc is dropped
silently by the client, so a missing item in-game with no log line is the symptom.
