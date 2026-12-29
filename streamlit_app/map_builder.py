import folium
import osmnx as ox
import streamlit as st
from folium.plugins import Draw


@st.cache_data(show_spinner=False)
def geocode_location(location: str) -> tuple[float, float]:
    return ox.geocode(location)


def drawing_map(center: tuple[float, float]) -> folium.Map:
    """A map on which only polygons and rectangles can be drawn."""
    m = folium.Map(location=center, zoom_start=13)
    unsupported = ("polyline", "circle", "marker", "circlemarker")
    Draw(draw_options={shape: False for shape in unsupported}).add_to(m)
    return m


def locations_map(locations: list) -> folium.Map:
    m = folium.Map()
    for location in locations:
        folium.Marker(
            location, popup="Fibre pole detected", icon=folium.Icon(color="green")
        ).add_to(m)
    m.fit_bounds(m.get_bounds(), max_zoom=16)
    return m
