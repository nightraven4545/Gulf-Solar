"""Pull public inputs: PVGIS site yields and the KAPSARC project list. Raw responses are kept in data/raw.

`python -m nrep.fetch images` instead pulls the case page pictures: Sentinel-2 plant views and
credited Wikimedia Commons photos, listed with their credits in data/images.csv.
"""

import csv
import html
import io
import json
import math
import re
import sys
import urllib.parse
import urllib.request
from datetime import date
from pathlib import Path

from matplotlib.path import Path as Polygon
from PIL import Image

DATA = Path(__file__).resolve().parents[2] / "data"
PVGIS = "https://re.jrc.ec.europa.eu/api/v5_3/PVcalc"
BORDERS = "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_0_countries.geojson"
REGION = {"SAU", "OMN", "ARE", "QAT", "KWT", "BHR", "YEM", "IRQ", "JOR", "EGY", "IRN", "ISR", "PSX", "SDN", "ERI", "DJI",
          "ETH", "SYR", "LBN"}
KAPSARC = (
    "https://datasource.kapsarc.org/api/explore/v2.1/catalog/datasets/"
    "saudi-arabia-planned-and-installed-renewables-by-project/records?limit=100"
)


def get_json(url):
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.load(r)


def pvgis_tracked(lat, lon):
    # Horizontal N-S single-axis tracker; loss=0 so system losses stay explicit in the model.
    q = f"?lat={lat}&lon={lon}&peakpower=1&loss=0&inclined_axis=1&inclinedaxisangle=0&outputformat=json"
    return get_json(PVGIS + q)


def fetch_yields():
    out_dir = DATA / "raw" / "pvgis"
    out_dir.mkdir(parents=True, exist_ok=True)
    sites = {}
    for r in csv.DictReader((DATA / "tracker.csv").read_text().splitlines()):
        if r["lat"] and r["lon"]:
            sites.setdefault((r["lat"], r["lon"]), []).append(r["id"])

    rows = []
    for (lat, lon), ids in sorted(sites.items()):
        raw = out_dir / f"{lat}_{lon}.json"
        if not raw.exists():
            raw.write_text(json.dumps(pvgis_tracked(lat, lon)))
        d = json.loads(raw.read_text())
        t = d["outputs"]["totals"]["inclined_axis"]
        rows.append({
            "lat": lat, "lon": lon, "projects": ";".join(ids),
            "elevation_m": d["inputs"]["location"]["elevation"],
            "radiation_db": d["inputs"]["meteo_data"]["radiation_db"],
            "poa_kwh_m2_yr": t["H(i)_y"],
            "yield_kwh_kwp_yr": t["E_y"],
            "pvgis_loss_pct": t["l_total"],
        })

    with open(DATA / "yield.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows


def fetch_borders():
    """Natural Earth 1:50m boundaries (public domain), trimmed to the region."""
    path = DATA / "raw" / "borders_mena.geojson"
    if not path.exists():
        d = get_json(BORDERS)
        feats = [{"type": "Feature", "properties": {"iso": f["properties"]["ADM0_A3"], "name": f["properties"]["NAME"]},
                  "geometry": f["geometry"]} for f in d["features"] if f["properties"]["ADM0_A3"] in REGION]
        path.write_text(json.dumps({"type": "FeatureCollection", "features": feats}))
    return json.loads(path.read_text())


def polygons(geometry):
    rings = [geometry["coordinates"]] if geometry["type"] == "Polygon" else geometry["coordinates"]
    return [Polygon(poly[0]) for poly in rings]


def fetch_grid(step=1.0):
    """PVGIS tracked yield on a regular grid over Saudi Arabia and Oman, for the resource map."""
    shapes = {f["properties"]["iso"]: polygons(f["geometry"]) for f in fetch_borders()["features"]
              if f["properties"]["iso"] in ("SAU", "OMN")}
    out_dir = DATA / "raw" / "pvgis_grid"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    lat = 16.5
    while lat < 32.6:
        lon = 34.5
        while lon < 60.0:
            iso = next((k for k, ps in shapes.items() if any(p.contains_point((lon, lat)) for p in ps)), None)
            if iso:
                raw = out_dir / f"{lat:.1f}_{lon:.1f}.json"
                if not raw.exists():
                    raw.write_text(json.dumps(pvgis_tracked(lat, lon)))
                t = json.loads(raw.read_text())["outputs"]["totals"]["inclined_axis"]
                if t["E_y"] is not None:  # PVGIS returns nulls for a few cells with missing satellite data
                    rows.append({"lat": lat, "lon": lon, "country": iso, "yield_kwh_kwp_yr": t["E_y"]})
            lon += step
        lat += step
    with open(DATA / "yield_grid.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys())
        w.writeheader()
        w.writerows(rows)
    return rows


def fetch_kapsarc():
    path = DATA / "raw" / f"kapsarc_renewables_by_project_{date.today()}.json"
    path.write_text(json.dumps(get_json(KAPSARC)))
    return path


UA = {"User-Agent": "GulfSolarCase/1.0 (https://github.com/nightraven4545/Gulf-Solar)"}
IMG = DATA.parent / "web" / "public" / "img"
S2_ITEM = "https://planetarycomputer.microsoft.com/api/stac/v1/collections/sentinel-2-l2a/items/"
S2_BBOX = "https://planetarycomputer.microsoft.com/api/data/v1/item/bbox/"
# Natural colour from the L2A red, green and blue bands. The ready-made `visual` asset clips bright
# sand to flat yellow, so the bands are stretched here instead (2026 L2A values carry a +1000 offset).
S2_STYLE = ("collection=sentinel-2-l2a&assets=B04&assets=B03&assets=B02&rescale=1000,6000"
            "&color_formula=Gamma+RGB+1.4&resampling=bilinear")
S2_CREDIT = ("Contains modified Copernicus Sentinel data", "Copernicus Sentinel data terms",
             "https://sentinels.copernicus.eu/documents/247904/690755/Sentinel_Data_Legal_Notice")
# Centres come from OpenStreetMap power=plant outlines; tracker.csv only has town-level points.
# Scenes were picked by eye from a Planetary Computer STAC search (2026-01-01 to 2026-11-15,
# eo:cloud_cover < 2, newest first): the newest whose footprint holds the whole crop with no local
# cloud or haze over the plant. Pinned so a rerun gives the same pictures.
# NAJRAN is left out: no plant or cleared site shows within 20 km of Hima, the reported area.
SCENES = [  # file, subject, title, lat, lon, width km, height km, pixel width, STAC item, alt text
    ("s2-SAKAKA.jpg", "SAKAKA", "Sakaka solar plant", 29.7272, 40.0959, 6, 6, 640,
     "S2C_MSIL2A_20261114T080201_R035_T37RFN_20261114T105805",
     "Satellite view of the Sakaka solar plant: a near-square block of dark tracker rows on flat sand, with its substation and a road along the northern edge"),
    ("s2-SHUAIBAH1.jpg", "SHUAIBAH1", "Shuaibah solar complex", 20.7368, 39.5852, 6, 6, 640,
     "S2C_MSIL2A_20261101T075051_R135_T37QEC_20261102T144448",
     "Satellite view of the middle of the Shuaibah 1 and 2 solar complex: dark blocks of tracker rows split by service roads, with a highway along its stepped south-west edge"),
    ("s2-SUDAIR.jpg", "SUDAIR", "Sudair solar plant", 25.7661, 45.5863, 6, 6, 640,
     "S2C_MSIL2A_20261115T073151_R049_T38RNP_20261115T105110",
     "Satellite view of the Sudair solar plant: a diamond of dark tracker blocks filling the frame, with its substation at the top left and a highway along the south-west side"),
    ("s2-SADAWI.jpg", "SADAWI", "Al Sadawi solar plant (under construction)", 28.1747, 46.4349,
     6, 6, 640, "S2C_MSIL2A_20261115T073151_R049_T38RPS_20261115T105110",
     "Satellite view of the Al Sadawi solar plant under construction: a graded grid of plots, part covered with dark blocks of panels, open desert at the edges"),
    ("s2-IBRI2.jpg", "IBRI2", "Ibri II and Ibri III solar plants", 23.347, 56.2165, 10, 10, 640,
     "S2A_MSIL2A_20261115T065311_R020_T40QDL_20261115T114103",
     "Satellite view of the Ibri II solar plant, a pale block of panel rows at the top right, and the cleared Ibri III site under construction to the south-west, in a gravel plain"),
    ("s2-MANAH1.jpg", "MANAH1", "Manah I and II solar plants", 22.6094, 57.6714, 8, 8, 640,
     "S2B_MSIL2A_20261115T064139_R120_T40QEL_20261115T102730",
     "Satellite view of the Manah I and II solar plants: two adjoining blocks of tracker rows in a stony plain cut by dry stream beds, with red hills to the south-east"),
    ("s2-hero-1920.jpg", "shuaibah-hero", "Shuaibah solar complex and the Red Sea coast", 20.745,
     39.5565, 18, 7.5, 1920, "S2C_MSIL2A_20261101T075051_R135_T37QEC_20261102T144448",
     "Satellite view of the Shuaibah solar complex on the Red Sea coast: dark blocks of trackers between a coastal lagoon to the west and dunes to the east"),
    ("s2-hero-1280.jpg", "shuaibah-hero", "Shuaibah solar complex and the Red Sea coast", 20.745,
     39.5565, 18, 7.5, 1280, "S2C_MSIL2A_20261101T075051_R135_T37QEC_20261102T144448",
     "Satellite view of the Shuaibah solar complex on the Red Sea coast: dark blocks of trackers between a coastal lagoon to the west and dunes to the east"),
    # Export routes, centred on OpenStreetMap features found with Nominatim; same scene rule, search
    # run to 2026-11-30. HORMUZ spans Kumzar (Musandam tip) to Larak island and sits as far south as
    # tile 40RDQ allows (26.13 N); no single tile holds both the strait and more of Musandam.
    ("s2-HORMUZ.jpg", "HORMUZ", "Strait of Hormuz and the Musandam tip", 26.495, 56.41, 80, 80, 800,
     "S2B_MSIL2A_20260909T064619_R020_T40RDQ_20260909T101755",
     "Satellite view of the Strait of Hormuz: the fjord-cut northern tip of Oman's Musandam peninsula at the bottom, open water across the strait, and Iran's Larak island at the top, with part of Qeshm island at the top left"),
    ("s2-QALHAT.jpg", "QALHAT", "Oman LNG terminal, Qalhat", 22.6599, 59.4057, 6, 6, 640,
     "S2C_MSIL2A_20261127T063211_R077_T40QGL_20261127T095103",
     "Satellite view of the Oman LNG plant at Qalhat near Sur: round storage tanks and process trains on a desert shore, with a jetty running out to an LNG carrier at its berth, and a power plant and a fertiliser plant further along the coast"),
    ("s2-YANBU.jpg", "YANBU", "Al Muajjiz crude terminal, Yanbu", 23.8235, 38.4143, 8, 8, 640,
     "S2A_MSIL2A_20261126T080201_R035_T37QDG_20261126T132709",
     "Satellite view of the Al Muajjiz crude oil terminal south of Yanbu on the Red Sea: a fenced farm of large round storage tanks, with a trestle across the fringing reef to tankers moored at the berths"),
    ("s2-RAS_TANURA.jpg", "RAS_TANURA", "Ras Tanura terminal", 26.6552, 50.1462, 10, 10, 640,
     "S2B_MSIL2A_20261127T072239_R006_T39RVK_20261127T093224",
     "Satellite view of the Ras Tanura terminal: a sand spit packed with round storage tanks and two loading piers, the Sea Island berths offshore and the refinery at the top left, between shallow turquoise flats and the open Gulf"),
    # Wide views for the Oman chapters. Centres measured on the Ibri and Manah scenes above.
    ("s2-IBRI2-wide.jpg", "ibri2-wide", "Ibri II solar plant", 23.3685, 56.2363, 8, 4.5, 1280,
     "S2C_MSIL2A_20261213T065301_R020_T40QDL_20261213T101013",
     "Satellite view of the Ibri II solar plant: a pale block of panel rows with a stepped eastern edge, alone on a brown gravel plain"),
    ("s2-MANAH-wide.jpg", "manah-wide", "Manah I and II solar plants", 22.6085, 57.6714, 8, 4.5, 1280,
     "S2B_MSIL2A_20261215T064259_R120_T40QEL_20261215T101109",
     "Satellite view of the Manah I and II solar plants: two dark blocks of tracker rows of similar size, side by side with one service road between them"),
    # No published address was found for the Sohar polysilicon plant. This is the one large process plant that
    # rose inside the Sohar free zone between the two dates, which fits the reported 22-month build (S207).
    ("s2-SOHAR-2023.jpg", "sohar-before", "Sohar free zone before the polysilicon plant", 24.4398, 56.5363, 4, 3, 640,
     "S2B_MSIL2A_20230329T064629_R020_T40RDN_20240823T165234",
     "Satellite view of the Sohar free zone in March 2023: a small solar field beside empty gravel ground"),
    ("s2-SOHAR.jpg", "sohar-after", "Sohar free zone with the polysilicon plant", 24.4398, 56.5363, 4, 3, 640,
     "S2C_MSIL2A_20261213T065301_R020_T40RDN_20261213T101013",
     "The same ground in December 2026: a dense block of long process buildings about a kilometre wide beside the solar field"),
]
COMMONS = [  # slug, kind, file page, alt text
    ("kapsarc-pv", "photo", "File:Kapsarc_Phoenix_Solar_AG.jpg",
     "Rows of blue fixed-tilt solar panels on gravel under a clear sky at the KAPSARC solar park in Riyadh"),
    ("desert-power-lines", "photo", "File:Power_lines_in_the_desert_(3849151403).jpg",
     "A high-voltage pylon and power lines between rocky desert hills near Riyadh, with a hazy sun low in the sky"),
    ("lng-carrier", "photo", "File:Lijmiliya_LNG_carrier_QatarGas.jpg",
     "The Qatari LNG carrier Lijmiliya at sea: a long red hull with a white deck and cargo housing on calm blue water"),
    ("pvout-saudi", "map", "File:Saudi-Arabia_PVOUT_Photovoltaic-power-potential-map_GlobalSolarAtlas_World-Bank-Esmap-Solargis.png",
     "World Bank map of Saudi Arabia shaded by solar power potential: most of the country yields 1,800 to 2,000 kWh per kWp a year, highest in the north-west highlands near Tabuk and lowest on the Jizan coast"),
]
FREE_LICENCE = re.compile(r"CC BY(-SA)? [\d.]+( [A-Za-z-]+)?|CC0( [\d.]+)?|Public domain")


def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=180) as r:
        return r.read()


def save_jpeg(im, path, limit):
    """Write the best JPEG quality that fits the page's byte budget."""
    for q in range(90, 30, -5):
        buf = io.BytesIO()
        im.convert("RGB").save(buf, "JPEG", quality=q, optimize=True, progressive=True)
        if buf.tell() < limit:
            path.write_bytes(buf.getvalue())
            return im.size
    raise ValueError(f"{path.name} does not fit in {limit} bytes")


def fetch_images():
    """Sentinel-2 plant views and Commons photos for the case page, with credits in images.csv."""
    IMG.mkdir(parents=True, exist_ok=True)
    rows, scenes = [], []
    for file, subject, title, lat, lon, w_km, h_km, px, item_id, alt in SCENES:
        # Flat-earth box, true to within 1 % at these sizes.
        dlat, dlon = h_km / 2 / 111.32, w_km / 2 / (111.32 * math.cos(math.radians(lat)))
        bbox = [lon - dlon, lat - dlat, lon + dlon, lat + dlat]
        item = json.loads(get(S2_ITEM + item_id))
        corners = [(bbox[0], bbox[1]), (bbox[0], bbox[3]), (bbox[2], bbox[1]), (bbox[2], bbox[3])]
        # ponytail: corner test assumes a convex footprint; use shapely if a swath edge cuts a crop
        if not any(p.contains_points(corners).all() for p in polygons(item["geometry"])):
            raise ValueError(f"{item_id} does not cover the whole {file} crop")
        size = f"{px}x{round(px * h_km / w_km)}"
        url = f"{S2_BBOX}{','.join(f'{v:.6f}' for v in bbox)}/{size}.png?item={item_id}&{S2_STYLE}"
        if (IMG / file).exists():  # keep the pictures already published; delete a file to redo it
            with Image.open(IMG / file) as im:
                width, height = im.size
        else:
            im = Image.open(io.BytesIO(get(url)))
            width, height = save_jpeg(im, IMG / file, 300_000 if "hero" in file else 150_000)
        day = item["properties"]["datetime"][:10]
        scenes.append({"file": file, "item": item_id, "datetime": item["properties"]["datetime"],
                       "eo:cloud_cover": item["properties"]["eo:cloud_cover"],
                       "bbox": [round(v, 6) for v in bbox], "render_url": url})
        rows.append({"file": file, "kind": "satellite", "subject": subject, "alt": alt, "lat": lat,
                     "lon": lon, "half_km": w_km / 2, "width": width, "height": height,
                     "credit": f"{S2_CREDIT[0]} {day[:4]}", "license": S2_CREDIT[1], "license_url": S2_CREDIT[2],
                     "source_url": S2_ITEM + item_id, "title": f"{title}, Sentinel-2, {day}"})
        print(file, item_id, width, height)
    (DATA / "raw" / "sentinel_scenes.json").write_text(json.dumps(scenes, indent=1) + "\n",
                                                       newline="\n")

    q = urllib.parse.urlencode({"action": "query", "prop": "imageinfo", "format": "json",
                                "iiprop": "url|extmetadata|size", "iiurlwidth": 1600,
                                "titles": "|".join(c[2] for c in COMMONS)})
    raw = get("https://commons.wikimedia.org/w/api.php?" + q)
    (DATA / "raw" / "commons.json").write_bytes(raw)
    pages = {p["title"]: p for p in json.loads(raw)["query"]["pages"].values()}
    for slug, kind, page, alt in COMMONS:
        file, p = f"cm-{slug}.jpg", pages[page.replace("_", " ")]
        info = p.get("imageinfo", [{}])[0]
        meta = {k: html.unescape(re.sub(r"<[^>]+>", "", v["value"])).strip()
                for k, v in info.get("extmetadata", {}).items() if isinstance(v["value"], str)}
        if not FREE_LICENCE.fullmatch(meta.get("LicenseShortName", "")):
            (IMG / file).unlink(missing_ok=True)  # never leave an unlicensed copy on the page
            print("skipped, missing or not CC BY, CC BY-SA or public domain:", page)
            continue
        if (IMG / file).exists():
            with Image.open(IMG / file) as im:
                width, height = im.size
        else:
            im = Image.open(io.BytesIO(get(info.get("thumburl") or info["url"])))
            if im.width > 1600:  # resize only: no crop or edit, so each work stays as published
                im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
            width, height = save_jpeg(im, IMG / file, 300_000 if kind == "map" else 150_000)
        # The uploader's Attribution line, where given, is the credit the licensor asked for.
        who = meta.get("Attribution") or meta["Artist"]
        rows.append({"file": file, "kind": kind, "subject": slug, "alt": alt, "lat": "", "lon": "",
                     "half_km": "", "width": width, "height": height,
                     "credit": f"{who}, {meta['LicenseShortName']}, via Wikimedia Commons",
                     "license": meta["LicenseShortName"], "license_url": meta.get("LicenseUrl", ""),
                     "source_url": info["descriptionurl"], "title": meta.get("ObjectName", page)})
        print(file, meta["LicenseShortName"], width, height)

    with open(DATA / "images.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    return rows


if __name__ == "__main__":
    if sys.argv[1:] == ["images"]:
        fetch_images()
    else:
        for r in fetch_yields():
            print(r["projects"], r["yield_kwh_kwp_yr"])
        print(len(fetch_grid()), "grid points")
        print(fetch_kapsarc())
