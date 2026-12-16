
import math

EARTH_RADIUS_KM = 6371


def haversine(lat1, lon1, lat2, lon2):
    lat1 = math.radians(float(lat1))
    lon1 = math.radians(float(lon1))
    lat2 = math.radians(float(lat2))
    lon2 = math.radians(float(lon2))

    dlat = lat2 - lat1
    dlon = lon2 - lon1

    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(lat1) * math.cos(lat2)
        * math.sin(dlon / 2) ** 2
    )

    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))

    return EARTH_RADIUS_KM * c


DEPOTS = {
    "DEL": (28.6139, 77.2090),
    "BOM": (19.0760, 72.8777),
    "BLR": (12.9716, 77.5946),
    "HYD": (17.3850, 78.4867)
}


def depot_distance(depot, pickup_lat, pickup_lon):
    if depot not in DEPOTS:
        raise ValueError(f"Unknown depot: {depot}")

    lat, lon = DEPOTS[depot]

    return haversine(
        lat, lon,
        pickup_lat, pickup_lon
    )
