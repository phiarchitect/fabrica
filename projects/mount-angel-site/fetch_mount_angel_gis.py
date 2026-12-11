"""Fetch authoritative broad-site GIS, 1 m DOGAMI LiDAR, parcels, buildings & ortho for Mount Angel Butte.

Stores all outputs strictly inside ``phiarchitect/fabrica/projects/mount-angel-site/data/``,
completely separate from ``phiarchitect/mountangel``.
"""

from __future__ import annotations

import json
import math
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROJ_DIR = Path(__file__).resolve().parent
OUT = PROJ_DIR / "data"
OUT.mkdir(parents=True, exist_ok=True)

# Exact Mount Angel Abbey Library survey anchor (read-only from mountangel)
LIB_LAT = 45.0579
LIB_LON = -122.7755
LIB_REF_NORTH_CW_DEG = 26.81

# Broad Mount Angel Butte bounding box (~1,400 m E-W x 1,200 m N-S)
# Centered slightly SE of Library to capture the entire Butte, Abbey Quad,
# Monastery, Seminary, Cemetery, Benedictine Brewery, Abbey Drive, and valley floor toe.
MIN_LON, MIN_LAT = -122.7827, 45.0512
MAX_LON, MAX_LAT = -122.7649, 45.0620

HEADERS = {"User-Agent": "phiarchitect-fabrica-gis/0.2 (Mount Angel broad site survey)"}


def fetch(url: str, data: bytes | None = None, timeout: int = 45) -> bytes:
    """Download bytes over HTTPS with a descriptive User-Agent."""
    req = urllib.request.Request(url, data=data, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def wgs84_to_utm10n(lon_deg: float, lat_deg: float) -> tuple[float, float]:
    """Exact WGS84 -> UTM Zone 10N (EPSG:26910) projection in metres."""
    a = 6378137.0
    f = 1.0 / 298.257223563
    e2 = f * (2.0 - f)
    ep2 = e2 / (1.0 - e2)
    k0 = 0.9996
    lon0 = math.radians(-123.0)
    lat = math.radians(lat_deg)
    lon = math.radians(lon_deg)
    n_val = a / math.sqrt(1.0 - e2 * math.sin(lat) ** 2)
    t_val = math.tan(lat) ** 2
    c_val = ep2 * math.cos(lat) ** 2
    a_val = math.cos(lat) * (lon - lon0)
    m_val = a * (
        (1.0 - e2 / 4.0 - 3.0 * e2**2 / 64.0 - 5.0 * e2**3 / 256.0) * lat
        - (3.0 * e2 / 8.0 + 3.0 * e2**2 / 32.0 + 45.0 * e2**3 / 1024.0) * math.sin(2.0 * lat)
        + (15.0 * e2**2 / 256.0 + 45.0 * e2**3 / 1024.0) * math.sin(4.0 * lat)
        - (35.0 * e2**3 / 3072.0) * math.sin(6.0 * lat)
    )
    easting = 500000.0 + k0 * n_val * (
        a_val
        + (1.0 - t_val + c_val) * a_val**3 / 6.0
        + (5.0 - 18.0 * t_val + t_val**2 + 72.0 * c_val - 58.0 * ep2) * a_val**5 / 120.0
    )
    northing = k0 * (
        m_val
        + n_val
        * math.tan(lat)
        * (
            a_val**2 / 2.0
            + (5.0 - t_val + 9.0 * c_val + 4.0 * c_val**2) * a_val**4 / 24.0
            + (61.0 - 58.0 * t_val + t_val**2 + 600.0 * c_val - 330.0 * ep2) * a_val**6 / 720.0
        )
    )
    return easting, northing


def lonlat_to_tile_xy(lon_deg: float, lat_deg: float, z: int) -> tuple[float, float]:
    """Slippy tile fractional (x, y) for Web Mercator zoom level z."""
    n = 2**z
    x = (lon_deg + 180.0) / 360.0 * n
    lat_rad = math.radians(lat_deg)
    y = (1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n
    return x, y


def query_esri_geojson(layer_url: str, bbox_wgs84: tuple[float, float, float, float]) -> dict:
    """Query an ArcGIS FeatureServer/MapServer layer as GeoJSON within bbox."""
    min_lon, min_lat, max_lon, max_lat = bbox_wgs84
    params = urllib.parse.urlencode(
        {
            "geometry": f"{min_lon},{min_lat},{max_lon},{max_lat}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "*",
            "outSR": "4326",
            "f": "geojson",
        }
    )
    return json.loads(fetch(f"{layer_url.rstrip('/')}/query?{params}", timeout=45))


def main() -> None:
    """Download all authoritative GIS/LiDAR base layers for Mount Angel Butte."""
    lib_e, lib_n = wgs84_to_utm10n(LIB_LON, LIB_LAT)
    e_min, n_min = wgs84_to_utm10n(MIN_LON, MIN_LAT)
    e_max, n_max = wgs84_to_utm10n(MAX_LON, MAX_LAT)
    e0, n0 = math.floor(e_min), math.floor(n_min)
    e1, n1 = math.ceil(e_max), math.ceil(n_max)
    w_m, h_m = e1 - e0, n1 - n0
    print(f"Mount Angel Library WP #3: UTM 10N E={lib_e:.2f} m, N={lib_n:.2f} m")
    print(f"Broad Site UTM 10N bbox: E=[{e0}, {e1}] ({w_m} m), N=[{n0}, {n1}] ({h_m} m)")

    bbox_meta = {
        "site": "Mount Angel Abbey Butte (Broad Site)",
        "crs": "EPSG:26910",
        "datum_library_wgs84": [LIB_LON, LIB_LAT],
        "datum_library_utm10n": [round(lib_e, 3), round(lib_n, 3)],
        "library_ref_north_cw_deg": LIB_REF_NORTH_CW_DEG,
        "wgs84_bbox": [MIN_LON, MIN_LAT, MAX_LON, MAX_LAT],
        "utm10n_bbox": [e0, n0, e1, n1],
        "width_m": w_m,
        "height_m": h_m,
        "pixel_size_m": 1.0,
    }
    (OUT / "bbox_meta.json").write_text(json.dumps(bbox_meta, indent=2), encoding="utf-8")

    # 1. DOGAMI Statewide 1 m LiDAR Bare-Earth DTM & Highest-Hit DSM
    for label, service in [
        ("dtm", "DIGITAL_TERRAIN_MODEL_MOSAIC"),
        ("dsm", "DIGITAL_SURFACE_MODEL_MOSAIC"),
    ]:
        print(f"\n[1-{label}] Fetching DOGAMI {service} ({w_m}x{h_m} @ 1 m/px)...")
        base = f"https://gis.dogami.oregon.gov/arcgis/rest/services/lidar/{service}/ImageServer"
        try:
            exp_params = urllib.parse.urlencode(
                {
                    "bbox": f"{e0},{n0},{e1},{n1}",
                    "bboxSR": "26910",
                    "imageSR": "26910",
                    "size": f"{w_m},{h_m}",
                    "format": "tiff",
                    "pixelType": "F32",
                    "noData": "-9999",
                    "interpolation": "RSP_BilinearInterpolation",
                    "f": "image",
                }
            )
            tiff_bytes = fetch(f"{base}/exportImage?{exp_params}", timeout=90)
            out_path = OUT / f"mount_angel_dogami_{label}_1m.tif"
            out_path.write_bytes(tiff_bytes)
            print(f"  Saved {out_path.name} ({len(tiff_bytes):,} bytes, hdr={tiff_bytes[:4]!r})")
        except Exception as exc:
            print(f"  DOGAMI {label} error: {exc}")

    # 2. DOGAMI Statewide Oregon Building Footprints (ORBLD_ID + ROOF_MEAN/ROOF_MAX)
    print("\n[2] Fetching Oregon DOGAMI Building Footprints...")
    bldg_url = (
        "https://services8.arcgis.com/8PAo5HGmvRMlF2eU/arcgis/rest/services/"
        "Building_Footprints/FeatureServer/0"
    )
    try:
        gj = query_esri_geojson(bldg_url, (MIN_LON, MIN_LAT, MAX_LON, MAX_LAT))
        feats = gj.get("features", [])
        (OUT / "gis_building_footprints.geojson").write_text(
            json.dumps(gj, indent=2), encoding="utf-8"
        )
        print(f"  Saved {len(feats)} DOGAMI building footprints")
        if feats:
            print("  Keys:", list(feats[0].get("properties", {}).keys())[:12])
    except Exception as exc:
        print(f"  DOGAMI Building Footprints error: {exc}")

    # 3. Marion County ORMAP Taxlots (try GEOHub taxlot24, GEOHub search, & Marion County REST)
    print("\n[3] Fetching Marion County ORMAP Taxlots...")
    taxlot_candidates = [
        (
            "oregon_geohub_taxlot24",
            "https://services3.arcgis.com/MiIvpOH5WqZfaAvr/arcgis/rest/services/taxlot24/FeatureServer/0",
        ),
        (
            "marion_public_parcels",
            "https://gis.co.marion.or.us/arcgis/rest/services/Public/Parcels/MapServer/0",
        ),
        (
            "marion_open_parcels",
            "https://apps.co.marion.or.us/arcgis/rest/services/Public/Parcels/MapServer/0",
        ),
    ]
    taxlots_saved = False
    for label, url in taxlot_candidates:
        try:
            gj = query_esri_geojson(url, (MIN_LON, MIN_LAT, MAX_LON, MAX_LAT))
            feats = gj.get("features", [])
            if feats:
                (OUT / "gis_taxlots_marion.geojson").write_text(
                    json.dumps(gj, indent=2), encoding="utf-8"
                )
                print(f"  >>> SUCCESS ({label}): {len(feats)} Marion County taxlots")
                print("  Keys:", list(feats[0].get("properties", {}).keys())[:12])
                taxlots_saved = True
                break
            print(f"  ... {label}: 0 features (err={gj.get('error')})")
        except Exception as exc:
            print(f"  ... {label} failed: {exc}")

    if not taxlots_saved:
        print("  Probing Oregon GEOHub API v3 for Marion County taxlot FeatureServers...")
        for q_str in ("marion%20taxlot", "marion%20parcel", "marion%20zoning"):
            try:
                j = json.loads(
                    fetch(f"https://geohub.oregon.gov/api/v3/datasets?q={q_str}&page[size]=8", timeout=20)
                )
                for d in j.get("data", []):
                    attrs = d.get("attributes", {})
                    svc = attrs.get("url") or ""
                    print(f"    GEOHub: {attrs.get('name')} | {svc}")
                    if ("FeatureServer" in svc or "MapServer" in svc) and not taxlots_saved:
                        q_base = svc.rstrip("/")
                        if not q_base[-1].isdigit():
                            q_base += "/0"
                        try:
                            gj = query_esri_geojson(q_base, (MIN_LON, MIN_LAT, MAX_LON, MAX_LAT))
                            feats = gj.get("features", [])
                            if feats:
                                (OUT / "gis_taxlots_marion.geojson").write_text(
                                    json.dumps(gj, indent=2), encoding="utf-8"
                                )
                                print(f"    >>> SAVED {len(feats)} features from {q_base}")
                                taxlots_saved = True
                        except Exception:
                            pass
            except Exception as exc:
                print(f"    GEOHub search error ({q_str}): {exc}")

    # 4. OpenStreetMap Overpass (named campus buildings, Abbey Drive, walkways, landuse, natural)
    print("\n[4] Fetching OpenStreetMap Overpass features...")
    overpass_q = f"""
[out:json][timeout:30];
(
  way["building"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  relation["building"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  way["highway"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  way["waterway"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  way["landuse"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  way["natural"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  node["name"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
  way["amenity"]({MIN_LAT},{MIN_LON},{MAX_LAT},{MAX_LON});
);
out body;
>;
out skel qt;
"""
    for endpoint in (
        "https://overpass-api.de/api/interpreter",
        "https://lz4.overpass-api.de/api/interpreter",
        "https://overpass.kumi.systems/api/interpreter",
    ):
        try:
            raw = fetch(
                endpoint,
                data=urllib.parse.urlencode({"data": overpass_q}).encode("utf-8"),
                timeout=45,
            )
            osm = json.loads(raw)
            elems = osm.get("elements", [])
            bldgs = [e for e in elems if e.get("type") == "way" and "building" in e.get("tags", {})]
            hwys = [e for e in elems if e.get("type") == "way" and "highway" in e.get("tags", {})]
            named = [e for e in elems if "name" in e.get("tags", {})]
            (OUT / "mount_angel_osm.json").write_text(json.dumps(osm, indent=2), encoding="utf-8")
            print(
                f"  >>> OSM ({endpoint}): {len(elems)} elems | {len(bldgs)} buildings | "
                f"{len(hwys)} roads/paths | {len(named)} named features"
            )
            break
        except Exception as exc:
            print(f"  OSM {endpoint} error: {exc}")

    # 5. Esri World Imagery Z17 tiles (~0.84 m/px at 45°N — matches 1 m LiDAR cleanly)
    z = 17
    print(f"\n[5] Fetching Esri World Imagery Z{z} tiles...")
    tx0, ty1 = lonlat_to_tile_xy(MIN_LON, MIN_LAT, z)
    tx1, ty0 = lonlat_to_tile_xy(MAX_LON, MAX_LAT, z)
    ix0, ix1 = math.floor(tx0), math.floor(tx1)
    iy0, iy1 = math.floor(ty0), math.floor(ty1)
    tile_coords = [(x, y) for y in range(iy0, iy1 + 1) for x in range(ix0, ix1 + 1)]
    print(f"  Z={z}: X=[{ix0}..{ix1}] ({ix1 - ix0 + 1}), Y=[{iy0}..{iy1}] ({iy1 - iy0 + 1}) -> {len(tile_coords)} tiles")
    tile_dir = OUT / f"esri_z{z}"
    tile_dir.mkdir(exist_ok=True)

    def dl_tile(xy: tuple[int, int]) -> tuple[int, int, int]:
        x, y = xy
        dest = tile_dir / f"{z}_{x}_{y}.jpg"
        if dest.exists() and dest.stat().st_size > 100:
            return x, y, dest.stat().st_size
        url = (
            f"https://server.arcgisonline.com/ArcGIS/rest/services/"
            f"World_Imagery/MapServer/tile/{z}/{y}/{x}"
        )
        b = fetch(url, timeout=25)
        dest.write_bytes(b)
        return x, y, len(b)

    with ThreadPoolExecutor(max_workers=8) as ex:
        res = list(ex.map(dl_tile, tile_coords))
    print(f"  Downloaded {len(res)} Esri Z{z} tiles ({sum(r[2] for r in res):,} bytes total)")
    (OUT / "esri_tiles_meta.json").write_text(
        json.dumps({"z": z, "ix0": ix0, "ix1": ix1, "iy0": iy0, "iy1": iy1}, indent=2),
        encoding="utf-8",
    )
    print("\nMount Angel broad-site GIS fetch complete!")


if __name__ == "__main__":
    main()
