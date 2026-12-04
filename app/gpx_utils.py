import gpxpy
import json


def parse_gpx(gpx_content: bytes) -> dict:
    gpx = gpxpy.parse(gpx_content.decode("utf-8"))

    coordinates = []
    elevation_profile = []
    total_gain = 0.0
    last_elev = None

    for track in gpx.tracks:
        for segment in track.segments:
            if not segment.points:
                continue
            first = segment.points[0]
            for point in segment.points:
                coordinates.append([point.longitude, point.latitude])
                elev = point.elevation or 0.0
                try:
                    dist_km = point.distance_2d(first) / 1000
                except Exception:
                    dist_km = 0.0
                elevation_profile.append({
                    "dist": round(dist_km, 2),
                    "elev": round(elev, 1),
                })
                if last_elev is not None and elev > last_elev:
                    total_gain += (elev - last_elev)
                last_elev = elev

    distance_km = round(gpx.length_2d() / 1000, 2) if gpx.length_2d() else 0.0

    geojson = {
        "type": "Feature",
        "geometry": {"type": "LineString", "coordinates": coordinates},
        "properties": {},
    }

    return {
        "geojson": json.dumps(geojson),
        "elevation_profile": json.dumps(elevation_profile),
        "distance_km": distance_km,
        "elevation_gain_m": round(total_gain, 1),
    }