"""Fetch supplementary Marion County GIS layers (Roads, Soils, SurveyControl, Zoning) for Mount Angel Butte."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from pathlib import Path

OUT = Path(__file__).resolve().parent / "data"
META = json.loads((OUT / "bbox_meta.json").read_text(encoding="utf-8"))
MIN_LON, MIN_LAT, MAX_LON, MAX_LAT = META["wgs84_bbox"]
HEADERS = {"User-Agent": "phiarchitect-fabrica-gis/0.2 (Mount Angel broad site survey)"}
BASE = "https://gis.co.marion.or.us/arcgis/rest/services/Public"


def fetch_json(url: str, timeout: int = 30) -> dict:
    """GET JSON over HTTPS."""
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def query_layer(service: str, layer_id: int) -> dict:
    """Query one MapServer layer as WGS84 GeoJSON inside Mount Angel Butte bbox."""
    params = urllib.parse.urlencode(
        {
            "geometry": f"{MIN_LON},{MIN_LAT},{MAX_LON},{MAX_LAT}",
            "geometryType": "esriGeometryEnvelope",
            "inSR": "4326",
            "spatialRel": "esriSpatialRelIntersects",
            "outFields": "*",
            "outSR": "4326",
            "f": "geojson",
        }
    )
    return fetch_json(f"{BASE}/{service}/MapServer/{layer_id}/query?{params}", timeout=45)


def main() -> None:
    """Discover sublayers and download Roads, Soils, SurveyControl, and Zoning."""
    for service, slug in (
        ("Roads", "marion_roads"),
        ("Soils", "marion_soils"),
        ("SurveyControl", "marion_survey_control"),
        ("LandUsePlanningZoning", "marion_zoning"),
    ):
        try:
            info = fetch_json(f"{BASE}/{service}/MapServer?f=json")
            layers = info.get("layers", [])
            print(f"\n[{service}] layers: {[(ly['id'], ly['name']) for ly in layers]}")
            for ly in layers:
                if ly.get("subLayerIds"):
                    continue
                lid = ly["id"]
                try:
                    gj = query_layer(service, lid)
                    feats = gj.get("features", [])
                    if feats:
                        safe_ly = "".join(c if c.isalnum() else "_" for c in ly["name"].lower()).strip("_")
                        out_fn = OUT / f"gis_{slug}_{lid}_{safe_ly}.geojson"
                        out_fn.write_text(json.dumps(gj, indent=2), encoding="utf-8")
                        keys = list(feats[0].get("properties", {}).keys())[:10]
                        print(f"  >>> {out_fn.name}: {len(feats)} features | keys={keys}")
                    else:
                        print(f"  ... layer {lid} ({ly['name']}): 0 features")
                except Exception as exc:
                    print(f"  ... layer {lid} ({ly['name']}) error: {exc}")
        except Exception as exc:
            print(f"[{service}] info error: {exc}")


if __name__ == "__main__":
    main()
