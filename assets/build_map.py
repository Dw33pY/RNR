"""
Builds the Northern Corridor map used in the "Corridor" section.

Reads Natural Earth 50m country + lake outlines, projects them to a Mercator
plate, simplifies them, and writes an inline-SVG fragment (plus node pixel
positions) that the page embeds. Run from the project root:

    python assets/build_map.py
"""
import json, math, os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "src")

# ---- Map window (degrees) -------------------------------------------------
LON_MIN, LON_MAX = 31.55, 41.25
LAT_MIN, LAT_MAX = -5.05, 1.45
W = 1000

def merc(lat):
    """Mercator y in degrees, so it shares the px-per-degree scale with lon."""
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))

Y_MIN, Y_MAX = merc(LAT_MIN), merc(LAT_MAX)
SCALE = W / (LON_MAX - LON_MIN)
H = (Y_MAX - Y_MIN) * SCALE

def project(lon, lat):
    return (lon - LON_MIN) * SCALE, (Y_MAX - merc(lat)) * SCALE

# ---- Douglas-Peucker ------------------------------------------------------
def rdp(pts, eps):
    if len(pts) < 3:
        return pts
    def dist(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(x - x1, y - y1)
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = dist(pts[i], pts[0], pts[-1])
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        return rdp(pts[:idx + 1], eps)[:-1] + rdp(pts[idx:], eps)
    return [pts[0], pts[-1]]

def polygons(geom):
    if geom["type"] == "Polygon":
        return geom["coordinates"]
    if geom["type"] == "MultiPolygon":
        return [p[0] for p in geom["coordinates"]]
    return []

def path_for(geom, eps_deg=0.010, min_area=0.05):
    parts = []
    for ring in polygons(geom):
        pts = [project(lon, lat) for lon, lat in ring]
        if len(pts) < 4:
            continue
        area = abs(sum(pts[i][0] * pts[(i + 1) % len(pts)][1] -
                       pts[(i + 1) % len(pts)][0] * pts[i][1]
                       for i in range(len(pts))) / 2)
        if area < min_area * SCALE * SCALE:      # drop specks / tiny islands
            continue
        simp = rdp(pts, eps_deg * SCALE)
        parts.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in simp) + "Z")
    return " ".join(parts)

# ---- Corridor nodes (lon, lat) -------------------------------------------
NODES = {
    "mombasa": (39.6682, -4.0435),
    "nairobi": (36.8219, -1.2921),
    "naivasha": (36.4359, -0.7167),
    "nakuru": (36.0800, -0.3031),
    "eldoret": (35.2698, 0.5143),
    "malaba": (34.2833, 0.6333),
    "kampala": (32.5825, 0.3476),
    "namanga": (36.7833, -2.5500),
    "arusha": (36.6822, -3.3869),
    "kisumu": (34.7617, -0.0917),
}
PRIMARY = ["mombasa", "nairobi", "naivasha", "nakuru", "eldoret", "malaba", "kampala"]
BRANCH = ["nairobi", "namanga", "arusha"]
LAKE = ["nairobi", "kisumu"]

# Label placement, hand-set to avoid collisions across the plate.
# (text, node-or-coords, dx, dy, anchor, size)
LABELS = [
    ("MOMBASA", "mombasa", 16, 30, "start", 17),
    ("NAIROBI", "nairobi", 18, -8, "start", 17),
    ("ICDN · JKIA", "nairobi", 18, 14, "start", 11),
    ("NAKURU", "nakuru", -15, -6, "end", 14),
    ("MALABA", "malaba", 0, -26, "middle", 14),
    ("ELDORET", "eldoret", -14, -12, "end", 14),
    ("KAMPALA", "kampala", -17, 9, "end", 17),
    ("NAMANGA", "namanga", 15, 5, "start", 10.5),
    ("ARUSHA", "arusha", 14, 19, "start", 11),
    ("KISUMU", "kisumu", -14, 5, "end", 11),
]
COUNTRIES = [("KENYA", 37.9, 0.05, 20), ("TANZANIA", 36.0, -4.25, 16), ("UGANDA", 32.35, 0.85, 16)]

def smooth(names, tension=0.9):
    """Catmull-Rom through the nodes, emitted as a cubic bezier path."""
    p = [project(*NODES[n]) for n in names]
    if len(p) < 2:
        return ""
    d = f"M{p[0][0]:.1f},{p[0][1]:.1f}"
    for i in range(len(p) - 1):
        p0 = p[i - 1] if i > 0 else p[i]
        p1, p2 = p[i], p[i + 1]
        p3 = p[i + 2] if i + 2 < len(p) else p[i + 1]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6 * tension, p1[1] + (p2[1] - p0[1]) / 6 * tension)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6 * tension, p2[1] - (p3[1] - p1[1]) / 6 * tension)
        d += f"C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d

def main():
    countries = json.load(open(os.path.join(SRC, "countries50.geojson"), encoding="utf-8"))
    lakes = json.load(open(os.path.join(SRC, "lakes50.geojson"), encoding="utf-8"))
    feats = {f["properties"].get("ISO_A3"): f for f in countries["features"]}

    neighbours = ["UGA", "TZA", "RWA", "SSD", "ETH", "SOM", "BDI"]
    land = [path_for(feats[c]["geometry"], min_area=0.12) for c in neighbours if c in feats]
    kenya = path_for(feats["KEN"]["geometry"])

    water = []
    for f in lakes["features"]:
        nm = (f["properties"].get("name") or f["properties"].get("NAME") or "").lower()
        if "victoria" in nm:
            d = path_for(f["geometry"], min_area=0.01)
            if d:
                water.append(d)

    out = []
    out.append('<g class="map-grid" aria-hidden="true">')
    lon = 32.0
    while lon <= 41:
        x, _ = project(lon, 0)
        out.append(f'<line x1="{x:.1f}" y1="0" x2="{x:.1f}" y2="{H:.1f}"/>')
        lon += 2
    lat = -5.0
    while lat <= 1.5:
        _, y = project(0, lat)
        out.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}"/>')
        lat += 2
    out.append("</g>")

    out.append('<g class="map-land" aria-hidden="true">')
    for d in land:
        out.append(f'<path d="{d}"/>')
    out.append("</g>")

    out.append(f'<path class="map-kenya" d="{kenya}"/>')

    out.append('<g class="map-water" aria-hidden="true">')
    for d in water:
        out.append(f'<path d="{d}"/>')
    out.append("</g>")

    out.append(f'<path class="map-route" pathLength="1" d="{smooth(PRIMARY)}"/>')
    out.append(f'<path class="map-route map-route--spur" d="{smooth(BRANCH)}"/>')
    out.append(f'<path class="map-route map-route--spur" d="{smooth(LAKE)}"/>')

    out.append('<g class="map-nodes">')

    for n, ll in NODES.items():
        x, y = project(*ll)
        kind = "is-port" if n == "mombasa" else ("is-border" if n in ("malaba", "namanga") else "is-node")
        out.append(f'<circle class="map-node {kind}" cx="{x:.1f}" cy="{y:.1f}" r="{7 if kind == "is-port" else 5}"/>')
    out.append("</g>")

    out.append('<g class="map-labels">')
    for text, lx, ly, size in COUNTRIES:
        x, y = project(lx, ly)
        out.append(f'<text class="map-country-label" x="{x:.1f}" y="{y:.1f}" font-size="{size}">{text}</text>')
    for text, node, dx, dy, anchor, size in LABELS:
        x, y = project(*NODES[node])
        cls = "map-label map-label--major" if size >= 13 else "map-label"
        out.append(f'<text class="{cls}" x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" font-size="{size}">{text}</text>')
    out.append("</g>")

    # cartographic scale bar: 200 km at this latitude, in plate units
    km200 = 200 / 111.32 * SCALE
    sx, sy = 42, H - 34
    out.append('<g class="map-scale" aria-hidden="true">')
    out.append(f'<line x1="{sx}" y1="{sy}" x2="{sx + km200:.1f}" y2="{sy}"/>')
    out.append(f'<line x1="{sx}" y1="{sy - 5}" x2="{sx}" y2="{sy + 5}"/>')
    out.append(f'<line x1="{sx + km200:.1f}" y1="{sy - 5}" x2="{sx + km200:.1f}" y2="{sy + 5}"/>')
    out.append(f'<text x="{sx}" y="{sy - 12}" font-size="11">200 KM</text>')
    out.append("</g>")

    # cartographic scale bar — 200 km at this latitude, in plate units
    km200 = 200 / 111.32 * SCALE
    sx, sy = 42, H - 34
    out.append('<g class="map-scale" aria-hidden="true">')
    out.append(f'<line x1="{sx}" y1="{sy}" x2="{sx + km200:.1f}" y2="{sy}"/>')
    out.append(f'<line x1="{sx}" y1="{sy - 5}" x2="{sx}" y2="{sy + 5}"/>')
    out.append(f'<line x1="{sx + km200:.1f}" y1="{sy - 5}" x2="{sx + km200:.1f}" y2="{sy + 5}"/>')
    out.append(f'<text x="{sx}" y="{sy - 12}" font-size="11">200 KM</text>')
    out.append("</g>")

    svg = (f'<svg class="corridor-svg" viewBox="0 0 {W:.0f} {H:.0f}" role="img" '
           f'preserveAspectRatio="xMidYMid meet" aria-label="Map of the Northern Corridor: '
           f'Mombasa to Nairobi, Nakuru, Eldoret, Malaba and Kampala, with spurs to Namanga, '
           f'Arusha and Kisumu.">\n' + "\n".join(out) + "\n</svg>\n")
    open(os.path.join(HERE, "corridor.svg.html"), "w", encoding="utf-8").write(svg)

    print("viewBox", round(W), round(H))
    for k, v in NODES.items():
        x, y = project(*v)
        print(f"{k:9s} {x:7.1f} {y:7.1f}")
    print("kenya path chars", len(kenya), "| land blocks", len(land), "| water", len(water))

if __name__ == "__main__":
    main()
