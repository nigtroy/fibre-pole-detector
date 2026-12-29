import json

import streamlit as st
from streamlit_folium import st_folium

from about import show_about
from map_builder import locations_map

st.set_page_config(layout="wide")
st.title("Visualise on Map")
st.markdown(
    "See where fibre poles were found. Upload the JSON file you downloaded after running "
    "detection on a KML file or an area drawn on the map."
)

uploaded = st.sidebar.file_uploader("Upload location data", type=["json"])
show_about()

if uploaded:
    try:
        locations = [(float(lat), float(lng)) for lat, lng in json.load(uploaded)]
    except (ValueError, TypeError):
        st.error("This file is not location data downloaded from this app.")
        st.stop()
    if locations:
        st_folium(locations_map(locations), width=1500, height=800, returned_objects=[])
    else:
        st.info("This file contains no detected locations.")
