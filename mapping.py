#!/usr/bin/env python3
"""
Script Pembuat Peta Informasi Gempabumi - BMKG
Stasiun Geofisika Kelas I Deli Serdang

Alur:
1. Baca parameter gempa dari inputpeta.txt
2. Hitung keterangan lokasi & buat narasi
3. Load data sesar aktif (PuSGeN 2024)
4. Buat peta Folium + inset Cartopy
5. Generate HTML lengkap
6. Screenshot → PNG & JPG
"""

# ============================================================
# 1. IMPORT
# ============================================================
import folium
from folium.features import DivIcon
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
import time
import os
import re
import base64
import math
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont
from datetime import datetime, timedelta
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

try:
    import geopandas as gpd
    HAS_GEOPANDAS = True
except ImportError:
    HAS_GEOPANDAS = False
    print("ERROR: geopandas tidak tersedia. Diperlukan untuk membaca shapefile sesar.")
    raise SystemExit(1)

try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    HAS_CARTOPY = True
except ImportError:
    HAS_CARTOPY = False
    print("ERROR: cartopy tidak tersedia. Diperlukan untuk membuat inset peta.")
    raise SystemExit(1)

# ============================================================
# 2. KONFIGURASI
# ============================================================
INPUT_FILE          = "inputpeta.txt"
KOTAKAB_FILE        = "kotakab.txt"
SHP_SESAR           = "PusGeN2024_Shallow_Crustal_v5_12.shp"
LOGO_PATH           = "BMKG.png"

MAP_SIZE            = 700
PAGE_WIDTH          = 750
PAGE_HEIGHT         = 860

STASIUN             = "Stasiun Geofisika Kelas I Deli Serdang"

# ============================================================
# 3. FUNGSI BANTUAN GEOGRAFIS
# ============================================================
def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Hitung jarak haversine dalam kilometer."""
    R = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (math.sin(dphi / 2) ** 2 +
         math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2)
    return 2 * R * math.atan2(math.sqrt(a), math.sqrt(1 - a))

def bearing_deg(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Hitung bearing (arah) dari titik 1 ke titik 2 dalam derajat."""
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlon = math.radians(lon2 - lon1)
    x = math.sin(dlon) * math.cos(phi2)
    y = (math.cos(phi1) * math.sin(phi2) -
         math.sin(phi1) * math.cos(phi2) * math.cos(dlon))
    brng = math.degrees(math.atan2(x, y))
    return (brng + 360) % 360

def arah_mata_angin(bearing: float) -> str:
    """Konversi bearing menjadi arah mata angin dalam bahasa Indonesia."""
    directions = [
        (0, "Utara"), (45, "Timur Laut"), (90, "Timur"),
        (135, "Tenggara"), (180, "Selatan"), (225, "Barat Daya"),
        (270, "Barat"), (315, "Barat Laut"), (360, "Utara"),
    ]
    return min(directions, key=lambda d: abs(d[0] - bearing))[1]

def load_kotakab(path: str = KOTAKAB_FILE) -> list:
    """Muat daftar kota/kabupaten dari file teks."""
    data = []
    if not os.path.exists(path):
        print(f"WARNING: {path} tidak ditemukan.")
        return data

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            parts = line.split(maxsplit=2)
            if len(parts) >= 3:
                try:
                    la, lo = float(parts[0]), float(parts[1])
                    nama = parts[2].strip()
                    data.append((la, lo, nama))
                except ValueError:
                    continue
    print(f"  → {len(data)} kota/kabupaten dimuat dari {path}")
    return data

def cari_lokasi_terdekat(lat_epi: float, lon_epi: float, kotakab_list: list):
    """Cari kota/kabupaten terdekat dan arahnya dari episenter."""
    if not kotakab_list:
        return 0, "Utara", "INDONESIA"

    min_dist = float("inf")
    best = None
    for la, lo, nama in kotakab_list:
        d = haversine_km(lat_epi, lon_epi, la, lo)
        if d < min_dist:
            min_dist = d
            brng = bearing_deg(la, lo, lat_epi, lon_epi)
            arah = arah_mata_angin(brng)
            best = (round(min_dist), arah, nama)
    return best

def load_shapefile_polylines(shp_path: str) -> list:
    """Muat segmen sesar dari shapefile (LineString / MultiLineString)."""
    segments = []
    if not os.path.exists(shp_path):
        print(f"ERROR: File tidak ditemukan → {shp_path}")
        return segments

    try:
        gdf = gpd.read_file(shp_path)
        if gdf.crs is not None and gdf.crs.to_epsg() != 4326:
            gdf = gdf.to_crs(epsg=4326)

        for geom in gdf.geometry:
            if geom is None or geom.is_empty:
                continue
            if geom.geom_type == "LineString":
                coords = list(geom.coords)
                segments.append([[lat, lon] for lon, lat in coords])
            elif geom.geom_type == "MultiLineString":
                for line in geom.geoms:
                    coords = list(line.coords)
                    segments.append([[lat, lon] for lon, lat in coords])
            elif geom.geom_type == "GeometryCollection":
                for part in geom.geoms:
                    if part.geom_type == "LineString":
                        coords = list(part.coords)
                        segments.append([[lat, lon] for lon, lat in coords])
                    elif part.geom_type == "MultiLineString":
                        for line in part.geoms:
                            coords = list(line.coords)
                            segments.append([[lat, lon] for lon, lat in coords])
        print(f"  → {shp_path}: {len(segments)} segmen sesar dimuat")
    except Exception as e:
        print(f"ERROR membaca shapefile: {e}")
    return segments

# ============================================================
# 4. FUNGSI VISUALISASI
# ============================================================
def generate_inset_image(lat_epi: float, lon_epi: float, sesar_segs: list,
                         width_px: int = 240, height_px: int = 190) -> str:
    """
    Buat inset peta Sumatra menggunakan Cartopy.
    Mengembalikan data URI (base64 PNG).
    """
    lon_min, lon_max = 94.2, 106.8
    lat_min, lat_max = -6.2, 6.5
    dpi = 220
    SESAR_LW = 0.7

    fig = plt.figure(figsize=(width_px / dpi, height_px / dpi), dpi=dpi)
    ax = fig.add_subplot(1, 1, 1, projection=ccrs.PlateCarree())
    ax.set_extent([lon_min, lon_max, lat_min, lat_max], crs=ccrs.PlateCarree())

    ax.set_facecolor("#d6e6f2")
    fig.patch.set_facecolor("#d6e6f2")

    land = cfeature.NaturalEarthFeature(
        "physical", "land", "50m",
        edgecolor="#5a6b4a",
        facecolor="#c8d2b8",
        linewidth=0.55
    )
    ax.add_feature(land, zorder=1)
    ax.add_feature(cfeature.COASTLINE.with_scale("50m"),
                   edgecolor="#4a5a3a", linewidth=0.45, zorder=2)

    for seg in sesar_segs:
        if len(seg) < 2:
            continue
        arr = np.array(seg)
        ax.plot(arr[:, 1], arr[:, 0],
                color="#d00000", linewidth=SESAR_LW,
                linestyle=(0, (4, 2.5)),
                transform=ccrs.PlateCarree(),
                dash_capstyle="round", zorder=4)

    span = 1.30
    box_lon = [lon_epi - span, lon_epi + span, lon_epi + span, lon_epi - span, lon_epi - span]
    box_lat = [lat_epi + span, lat_epi + span, lat_epi - span, lat_epi - span, lat_epi + span]
    ax.fill(box_lon, box_lat,
            facecolor=(196/255, 30/255, 58/255, 0.20),
            edgecolor="#c41e3a", linewidth=1.15,
            transform=ccrs.PlateCarree(), zorder=5)
    ax.plot(box_lon, box_lat, color="#c41e3a", linewidth=1.15,
            transform=ccrs.PlateCarree(), zorder=5)

    ax.plot(lon_epi, lat_epi, marker="*", markersize=3.8,
            color="#ff0000", markeredgecolor="#000",
            markeredgewidth=0.35,
            transform=ccrs.PlateCarree(), zorder=6)

    ax.axis("off")
    plt.subplots_adjust(left=0, right=1, top=1, bottom=0)
    fig.canvas.draw()

    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi,
                bbox_inches="tight", pad_inches=0.025,
                facecolor=fig.get_facecolor(), transparent=False)
    plt.close(fig)
    buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode("utf-8")
    return f"data:image/png;base64,{b64}"

def buat_logo_placeholder(path: str = LOGO_PATH) -> None:
    """Buat logo BMKG placeholder jika file tidak ada."""
    if os.path.exists(path):
        return
    img = Image.new("RGBA", (100, 100), (0, 51, 102, 255))
    draw = ImageDraw.Draw(img)
    draw.ellipse([8, 8, 92, 92], fill=(255, 255, 255, 255))
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    draw.text((50, 48), "BMKG", fill=(0, 51, 102, 255), font=font, anchor="mm")
    img.save(path)
    print(f"Logo placeholder dibuat: {path}")

def load_logo_data_uri(path: str = LOGO_PATH) -> str:
    """Baca logo dan kembalikan sebagai data URI."""
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("utf-8")
    ext = os.path.splitext(path)[1].lower().replace(".", "")
    if ext == "jpg":
        ext = "jpeg"
    return f"data:image/{ext};base64,{b64}"

# ============================================================
# 5. MAIN PROCESS
# ============================================================
def main():
    # --------------------------------------------------------
    # 5.1 Baca & parse input
    # --------------------------------------------------------
    if not os.path.exists(INPUT_FILE):
        raise FileNotFoundError(f"File input tidak ditemukan: {INPUT_FILE}")

    with open(INPUT_FILE, "r", encoding="utf-8") as f:
        line = f.readline().strip()

    parts = line.split(";")

    datetime_str = parts[0].strip()
    mag = float(parts[3].strip())
    lat_str = parts[8].strip()
    lon_str = parts[9].strip()
    depth_str = parts[10].strip()
    region = parts[17].strip() if len(parts) > 17 else ""
    region = region.replace("Northern Sumatra, Indonesia", "Sumatra Utara, Indonesia")
    event_id = parts[18].strip() if len(parts) > 18 else ""

    lat = float(lat_str.replace("N", "").replace("S", "").strip())
    if "S" in lat_str.upper():
        lat = -lat

    lon = float(lon_str.replace("E", "").replace("W", "").strip())
    if "W" in lon_str.upper():
        lon = -lon

    depth = float(depth_str.replace("km", "").strip())

    # Konversi UTC → WIB
    try:
        dt_utc = datetime.strptime(datetime_str, "%Y-%m-%d %H:%M:%S")
        dt_wib = dt_utc + timedelta(hours=7)
        origin_time = dt_wib.strftime("%d-%b-%y %H:%M:%S WIB")
        file_time_suffix = dt_wib.strftime("%Y%m%d_%H%M%S")
        folder_time = dt_wib.strftime("%Y%m%d_%H%M%S")
    except Exception as e:
        print(f"Warning konversi waktu: {e}")
        origin_time = datetime_str + " WIB"
        file_time_suffix = "unknown"
        folder_time = "unknown"

    lat_display = f"{abs(lat):.2f} {'LU' if lat >= 0 else 'LS'}"
    lon_display = f"{abs(lon):.2f} {'BT' if lon >= 0 else 'BB'}"

    print("=== Input Parameter Gempabumi ===")
    print(f"Waktu UTC  : {datetime_str}")
    print(f"Waktu WIB  : {origin_time}")
    print(f"Magnitudo  : {mag}")
    print(f"Lintang    : {lat} ({lat_display})")
    print(f"Bujur      : {lon} ({lon_display})")
    print(f"Kedalaman  : {depth} km")
    print(f"Wilayah    : {region}")
    print(f"Event ID   : {event_id}")
    print("========================")

    # --------------------------------------------------------
    # 5.2 Hitung keterangan lokasi & narasi
    # --------------------------------------------------------
    kotakab = load_kotakab()
    jarak_km, arah, nama_kota = cari_lokasi_terdekat(lat, lon, kotakab)
    keterangan_lokasi = f"({jarak_km} km {arah} {nama_kota})"
    print(f"Keterangan lokasi: {keterangan_lokasi}")

    narasi = (
        f"Info Gempa Mag:{mag}, {origin_time}, "
        f"Lok: {lat_display} - {lon_display} {keterangan_lokasi}, "
        f"Kedlmn: {depth} km ::BMKG"
    )
    print(f"Narasi     : {narasi}")
    print("========================")

    with open("narasipeta.txt", "w", encoding="utf-8") as f:
        f.write(narasi + "\n")
    print("Narasi tersimpan: narasipeta.txt")

    # --------------------------------------------------------
    # 5.3 Buat folder output
    # --------------------------------------------------------
    safe_ket = re.sub(r"[^\w\-]", "", keterangan_lokasi.replace(" ", "_").replace("(", "").replace(")", ""))
    folder_name = f"{folder_time}_M{mag}_{safe_ket}"
    os.makedirs(folder_name, exist_ok=True)
    print(f"Folder output: {folder_name}/")

    # --------------------------------------------------------
    # 5.4 Load sesar & logo
    # --------------------------------------------------------
    print("Memuat data sesar aktif PuSGeN 2024...")
    SESAR_SEGMENTS = load_shapefile_polylines(SHP_SESAR)

    if not SESAR_SEGMENTS:
        raise RuntimeError(
            f"SESAR_SEGMENTS kosong. Pastikan file '{SHP_SESAR}' ada "
            "dan dapat dibaca oleh geopandas."
        )

    buat_logo_placeholder()
    logo_data_uri = load_logo_data_uri()

    # --------------------------------------------------------
    # 5.5 Buat peta Folium
    # --------------------------------------------------------
    m = folium.Map(
        location=[lat, lon],
        zoom_start=8,
        tiles="OpenStreetMap",
        control_scale=True,
        width=MAP_SIZE,
        height=MAP_SIZE,
        zoom_control=True,
    )

    for seg in SESAR_SEGMENTS:
        folium.PolyLine(
            locations=seg,
            color="#d00000",
            weight=2.6,
            opacity=0.92,
            dash_array="7 4",
            tooltip="Sesar Aktif (PusGeN 2024)",
        ).add_to(m)

    star_html = '''
    <div style="
        font-size: 42px;
        color: #ff0000;
        text-shadow: 0 0 4px #000, 0 0 8px #fff;
        line-height: 1;
        text-align: center;
    ">★</div>
    '''

    folium.Marker(
        location=[lat, lon],
        icon=DivIcon(icon_size=(40, 40), icon_anchor=(20, 20), html=star_html),
        popup=f"Episenter<br>Mag {mag}"
    ).add_to(m)

    folium.map.Marker(
        [lat + 0.08, lon],
        icon=DivIcon(
            icon_size=(90, 28),
            icon_anchor=(45, 28),
            html=f'''
            <div style="
                font-family: Arial, sans-serif;
                font-size: 13px;
                font-weight: bold;
                color: #111;
                background: rgba(255,255,255,0.9);
                border: 1.5px solid #c41e3a;
                border-radius: 5px;
                padding: 2px 8px;
                text-align: center;
                box-shadow: 0 1px 4px rgba(0,0,0,0.3);
            ">Mag {mag}</div>
            '''
        )
    ).add_to(m)

    map_html_path = os.path.join(folder_name, "map_only.html")
    m.save(map_html_path)

    # --------------------------------------------------------
    # 5.6 Generate inset
    # --------------------------------------------------------
    inset_data_uri = generate_inset_image(lat, lon, SESAR_SEGMENTS)

    # --------------------------------------------------------
    # 5.7 Susun HTML final
    # --------------------------------------------------------
    with open(map_html_path, "r", encoding="utf-8") as f:
        map_content = f.read()

    css_links = re.findall(r"<link[^>]*>", map_content)
    scripts = re.findall(r"<script[^>]*>.*?</script>", map_content, re.DOTALL)

    map_id = "map_1"
    map_div = re.search(r'<div class="folium-map"[^>]*id="([^"]+)"', map_content)
    if map_div:
        map_id = map_div.group(1)

    final_html = f"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>Informasi Gempabumi</title>
{''.join(css_links)}
<style>
    * {{ margin:0; padding:0; box-sizing:border-box; }}
    html, body {{
        width: {PAGE_WIDTH}px;
        height: {PAGE_HEIGHT}px;
        overflow: hidden;
        font-family: Arial, Helvetica, sans-serif;
        background: #e8eef5;
    }}
    .page {{
        width: {PAGE_WIDTH}px;
        height: {PAGE_HEIGHT}px;
        display: flex;
        flex-direction: column;
        background: #fff;
        border: 1px solid #ccc;
    }}
    .header {{
        background: linear-gradient(90deg, #003366, #005599);
        color: white;
        padding: 12px 16px;
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 14px;
        border-bottom: 4px solid #c41e3a;
        flex-shrink: 0;
    }}
    .header .logo {{
        width: 56px;
        height: 56px;
        object-fit: contain;
        background: white;
        border-radius: 6px;
        padding: 3px;
        flex-shrink: 0;
    }}
    .header .title-wrap {{ text-align: center; }}
    .header h1 {{
        font-size: 26px;
        font-weight: 700;
        letter-spacing: 1.2px;
        text-transform: uppercase;
        margin: 0;
        line-height: 1.2;
    }}
    .header .sub {{ font-size: 15px; opacity: 0.9; margin-top: 2px; }}
    .origin-bar {{
        background: #fff;
        border-bottom: 2px solid #c41e3a;
        padding: 7px 16px;
        text-align: center;
        flex-shrink: 0;
    }}
    .origin-bar .ot-label {{
        font-size: 10px;
        color: #666;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }}
    .origin-bar .ot-value {{ font-size: 16px; font-weight: 700; color: #c41e3a; }}
    .map-wrapper {{
        flex: 1;
        display: flex;
        justify-content: center;
        align-items: center;
        background: #f0f4f8;
        position: relative;
        min-height: 0;
        padding: 8px;
    }}
    .map-box {{
        width: {MAP_SIZE}px;
        height: {MAP_SIZE}px;
        position: relative;
        border: 2px solid #003366;
        box-shadow: 0 2px 8px rgba(0,0,0,0.15);
        overflow: hidden;
    }}
    .map-box .folium-map {{
        width: 100% !important;
        height: 100% !important;
        position: absolute !important;
        top: 0; left: 0;
    }}
    .param-overlay {{
        position: absolute;
        bottom: 0; left: 0; right: 0;
        background: linear-gradient(to top, rgba(0,30,60,0.92) 0%, rgba(0,40,80,0.85) 70%, rgba(0,40,80,0.0) 100%);
        color: white;
        padding: 28px 14px 12px 14px;
        display: flex;
        justify-content: space-around;
        align-items: flex-end;
        z-index: 1000;
        pointer-events: none;
    }}
    .param-item {{ text-align: center; flex: 1; }}
    .param-item .lbl {{
        font-size: 10px;
        text-transform: uppercase;
        letter-spacing: 0.6px;
        opacity: 0.85;
        margin-bottom: 3px;
        font-weight: 600;
    }}
    .param-item .val {{ font-size: 18px; font-weight: 700; line-height: 1.2; }}
    .param-item.mag .val {{ color: #ff6b6b; font-size: 22px; }}
    .param-item .unit {{ font-size: 12px; font-weight: 500; opacity: 0.9; }}
    .compass {{
        position: absolute;
        top: 10px; right: 10px;
        width: 56px; height: 68px;
        z-index: 1100;
        background: rgba(255,255,255,0.94);
        border: 1.5px solid #003366;
        border-radius: 6px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        padding: 4px 2px 2px 2px;
    }}
    .compass svg {{ display: block; }}
    .compass .n-label {{
        font-family: Arial, sans-serif;
        font-size: 11px;
        font-weight: 800;
        color: #c41e3a;
        letter-spacing: 0.5px;
        margin-top: 1px;
        line-height: 1;
    }}
    .inset {{
        position: absolute;
        left: 10px; bottom: 78px;
        width: 210px;
        background: rgba(255,255,255,0.96);
        border: 1.5px solid #003366;
        border-radius: 4px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        z-index: 1100;
        padding: 3px;
        overflow: hidden;
    }}
    .inset img {{ display: block; width: 100%; height: auto; }}
    .legend {{
        position: absolute;
        right: 10px; bottom: 78px;
        background: rgba(255,255,255,0.95);
        border: 1.5px solid #003366;
        border-radius: 4px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.3);
        z-index: 1100;
        padding: 7px 10px;
        font-size: 10.5px;
        color: #111;
        line-height: 1.55;
        min-width: 118px;
    }}
    .legend .lg-title {{
        font-weight: 700;
        font-size: 10px;
        color: #003366;
        text-transform: uppercase;
        letter-spacing: 0.4px;
        margin-bottom: 4px;
        text-align: center;
    }}
    .legend .row {{ display: flex; align-items: center; gap: 7px; margin: 2px 0; }}
    .legend .star {{
        width: 16px; height: 16px;
        display: flex; align-items: center; justify-content: center;
        font-size: 14px; color: #ff0000; line-height: 1; flex-shrink: 0;
    }}
    .swatch-sesar {{
        width: 15px; height: 0;
        border-top: 3px dashed #d00000;
        flex-shrink: 0;
    }}
    .footer {{
        background: #003366;
        color: #fff;
        padding: 8px 14px;
        font-size: 11.5px;
        text-align: center;
        flex-shrink: 0;
        line-height: 1.35;
    }}
    .leaflet-control-zoom {{ margin-top: 8px !important; margin-left: 8px !important; }}
    .leaflet-control-attribution {{ font-size: 9px !important; }}
</style>
</head>
<body>
<div class="page">
    <div class="header">
        <img class="logo" src="{logo_data_uri}" alt="BMKG">
        <div class="title-wrap">
            <h1>INFORMASI GEMPABUMI</h1>
            <div class="sub">{STASIUN}</div>
        </div>
    </div>

    <div class="origin-bar">
        <div class="ot-label">Origin Time</div>
        <div class="ot-value">{origin_time}</div>
    </div>

    <div class="map-wrapper">
        <div class="map-box">
            <div class="folium-map" id="{map_id}" style="width:100%;height:100%;"></div>

            <div class="compass">
                <svg width="36" height="42" viewBox="0 0 36 42">
                    <line x1="18" y1="38" x2="18" y2="14" stroke="#003366" stroke-width="2.8"/>
                    <polygon points="18,4 11,16 18,13 25,16" fill="#c41e3a"/>
                    <line x1="11" y1="38" x2="25" y2="38" stroke="#003366" stroke-width="2"/>
                </svg>
                <div class="n-label">N</div>
            </div>

            <div class="inset">
                <img src="{inset_data_uri}" alt="Inset Sumatra">
            </div>

            <div class="legend">
                <div class="lg-title">Keterangan</div>
                <div class="row">
                    <span class="star">★</span>
                    <span>Episenter</span>
                </div>
                <div class="row">
                    <span class="swatch-sesar"></span>
                    <span>Sesar Aktif<br><small style="font-size:9px;opacity:0.85;">(PusGeN 2024)</small></span>
                </div>
            </div>

            <div class="param-overlay">
                <div class="param-item mag">
                    <div class="lbl">Magnitudo</div>
                    <div class="val">{mag} <span class="unit"></span></div>
                </div>
                <div class="param-item">
                    <div class="lbl">Kedalaman</div>
                    <div class="val">{depth} <span class="unit">km</span></div>
                </div>
                <div class="param-item">
                    <div class="lbl">Koordinat</div>
                    <div class="val" style="font-size:14px;">{lat_display}<br>{lon_display}</div>
                </div>
            </div>
        </div>
    </div>

    <div class="footer">
        {narasi}
    </div>
</div>

{''.join(scripts)}
</body>
</html>
"""

    html_path = os.path.join(folder_name, f"peta_gempabumi_{file_time_suffix}.html")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(final_html)
    print(f"HTML tersimpan: {html_path}")

    # --------------------------------------------------------
    # 5.8 Screenshot → PNG & JPG
    # --------------------------------------------------------
    chrome_options = Options()
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--window-size=750,1000")
    chrome_options.add_argument("--force-device-scale-factor=1")
    chrome_options.add_argument("--hide-scrollbars")
    chrome_options.add_argument("--disable-gpu")

    chrome_binaries = [
        "/usr/bin/google-chrome",
        "/usr/bin/google-chrome-stable",
        "/usr/bin/chromium-browser",
        "/usr/bin/chromium",
        "/snap/bin/chromium",
    ]
    for binary in chrome_binaries:
        if os.path.exists(binary):
            chrome_options.binary_location = binary
            print(f"Menggunakan browser: {binary}")
            break

    service = Service(ChromeDriverManager().install())
    driver = webdriver.Chrome(service=service, options=chrome_options)

    file_url = "file://" + os.path.abspath(html_path)
    driver.get(file_url)
    time.sleep(6)

    driver.execute_script("""
    document.documentElement.style.height = '860px';
    document.body.style.height = '860px';
    var page = document.querySelector('.page');
    if (page) page.style.height = '860px';
    """)
    time.sleep(1)

    png_path = os.path.join(folder_name, f"peta_gempabumi_{file_time_suffix}.png")
    driver.save_screenshot(png_path)
    driver.quit()
    print(f"PNG tersimpan: {png_path}")

    img = Image.open(png_path).convert("RGB")
    if img.height > 860:
        img = img.crop((0, 0, min(img.width, 780), 860))
    jpg_path = os.path.join(folder_name, f"peta_gempabumi_{file_time_suffix}.jpg")
    img.save(jpg_path, "JPEG", quality=100, optimize=True)
    print(f"JPG tersimpan: {jpg_path}")

    # --------------------------------------------------------
    # 5.9 Simpan narasi di folder output
    # --------------------------------------------------------
    with open(os.path.join(folder_name, "narasipeta.txt"), "w", encoding="utf-8") as f:
        f.write(narasi + "\n")

    try:
        img.show()
    except Exception as e:
        print(f"Tidak bisa membuka preview gambar: {e}")

    print("\n=== Selesai ===")
    print(f"Folder : {folder_name}/")
    print(f"  - {os.path.basename(html_path)}")
    print(f"  - {os.path.basename(png_path)}")
    print(f"  - {os.path.basename(jpg_path)}")
    print(f"  - narasipeta.txt")
    print(f"Keterangan lokasi: {keterangan_lokasi}")

# ============================================================
# ENTRY POINT
# ============================================================
if __name__ == "__main__":
    main()