"""Read an area from KML or a drawn shape, and sample road locations inside it."""
from pathlib import Path
from xml.etree import ElementTree

import numpy as np
import osmnx as ox
from shapely.geometry import Polygon

MAX_AREA_KM2 = 50  # Larger road networks are slow and can exhaust a small host's memory.

ox.settings.cache_folder = str(Path(__file__).parent / "cache")


def polygon_from_kml(content: bytes) -> Polygon:
    """Return the first polygon in a KML file."""
    try:
        root = ElementTree.fromstring(content)
    except ElementTree.ParseError as error:
        raise ValueError(f"This is not a valid KML file: {error}") from None
    coordinates = root.find(".//{*}Polygon/{*}outerBoundaryIs//{*}coordinates")
    if coordinates is None or not coordinates.text:
        raise ValueError("No polygon found in this KML file.")
    return Polygon([tuple(map(float, p.split(",")[:2])) for p in coordinates.text.split()])


def polygon_from_drawings(drawings: list[dict] | None) -> Polygon:
    """Return the most recently drawn polygon or rectangle."""
    for drawing in reversed(drawings or []):
        if drawing["geometry"]["type"] == "Polygon":
            return Polygon(drawing["geometry"]["coordinates"][0])
    raise ValueError("Draw a polygon or rectangle on the map first.")


def sample_locations(polygon: Polygon, n: int) -> list[tuple[float, float]]:
    """Sample n (lat, lng) points along drivable roads, weighted by road length."""
    if not polygon.is_valid:
        raise ValueError("The area's outline crosses itself. Draw a simpler shape.")
    area_km2 = ox.projection.project_geometry(polygon)[0].area / 1e6
    if area_km2 > MAX_AREA_KM2:
        raise ValueError(f"The area is {area_km2:,.0f} km². The limit is {MAX_AREA_KM2} km².")

    graph = ox.project_graph(ox.graph_from_polygon(polygon, network_type="drive"))
    edges = ox.graph_to_gdfs(graph, nodes=False)
    rng = np.random.default_rng()
    chosen = rng.choice(len(edges), size=n, p=edges["length"] / edges["length"].sum())
    lines = edges.geometry.iloc[chosen]
    points = lines.interpolate(rng.random(n), normalized=True).to_crs(4326)
    return [(point.y, point.x) for point in points]
