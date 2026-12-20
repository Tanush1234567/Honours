"""Fractional demand and water deposited inside the predicted active footprint."""
import math
from collections import defaultdict
from shapely.affinity import translate
from shapely.geometry import box
from shapely.prepared import prep
from .drop_pattern import footprint_polygon, _integrated_fraction


def polygon_parts(geometry):
    if geometry.geom_type == "Polygon":
        yield geometry
    else:
        for part in getattr(geometry, "geoms", ()):
            yield from polygon_parts(part)


def apply_perimeter_areas(s, perimeters):
    cfg, ref = s.settings, s.georef
    tr = ref["transform"]
    area = abs(tr.a * tr.e)
    width = cfg.drop_k * cfg.drop_height_m ** 1.5
    params = (cfg.drop_heading_deg, width, cfg.drop_ramp_m, cfg.drop_plateau_m)
    shape = footprint_polygon(cfg.drop_heading_deg, cfg.drop_k, cfg.drop_height_m,
                              cfg.drop_ramp_m, cfg.drop_plateau_m)
    origins = defaultdict(list)
    for origin, footprint in s.footprints.items():
        for cell in footprint:
            origins[cell].append(origin)
    demands, credits = {}, {}
    boxes = {}
    for row, col in s.burning:
        x, y = tr * (col, row)
        boxes[row, col] = box(x, y + tr.e, x + tr.a, y)
    for t in range(1, cfg.horizon_steps + 1):
        geometry = perimeters[t]
        prepared = prep(geometry)
        for cell, bounds in boxes.items():
            if t < s.arrival_steps[cell] or prepared.covers(bounds):
                continue
            covered = geometry.intersection(bounds)
            if covered.area <= 0:
                raise ValueError(f"Missing native area for burning cell {cell} at boundary {t}")
            demands[cell, t] = max(1, math.ceil(cfg.water_demand_l_m2 * min(area, covered.area)))
            for origin in origins[cell]:
                row, col = origin
                x, y = tr * (col + 0.5, row + 0.5)
                overlap = shape.intersection(translate(covered, xoff=-x, yoff=-y))
                mass = sum(_integrated_fraction(poly, *params) for poly in polygon_parts(overlap)
                           if poly.area > 0)
                litres = min(s.footprints[origin][cell], math.floor(cfg.drop_volume_l * mass))
                credits.setdefault((origin, t), {})[cell] = litres
    s.partial_demands, s.partial_credits = demands, credits
