// Pick the storefront file for a client build. Drop this into your Econ server.
// `ver` is the JWT "ver" claim, e.g. "20230414", "20250718.01", "20260323.14".
// Compare only the first 8 characters (YYYYMMDD): "20250718.01" is not an integer.
const BUILDS = ["20230414", "20240105", "20250718.01", "20260323.14"]; // oldest -> newest

function pickBuild(ver) {
  const n = parseInt(String(ver ?? "").slice(0, 8), 10);
  if (!Number.isFinite(n)) return null;                       // no/garbled ver -> use default file
  let best = BUILDS[0];                                       // older than all -> oldest list
  for (const b of BUILDS) if (parseInt(b.slice(0, 8), 10) <= n) best = b;
  return best;                                                // newest build <= client build
}

// storefront id 3 -> "sf3-<build>.json"; every other storefront stays "sf<id>.json"
function storefrontFile(id, ver) {
  if (id !== 3) return `sf${id}.json`;
  const b = pickBuild(ver);
  return b ? `sf3-${b}.json` : "sf3-2025.json";               // keep your current default
}

module.exports = { pickBuild, storefrontFile, BUILDS };
