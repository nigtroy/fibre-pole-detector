import json

import streamlit as st
from PIL import Image, UnidentifiedImageError
from streamlit_folium import st_folium

from about import show_about
from detector import detect, draw_detections
from extract_from_area import polygon_from_drawings, polygon_from_kml, sample_locations
from map_builder import drawing_map, geocode_location
from streetview import StreetViewError, fetch_images

AREA_HEADINGS = [90, 270]


def get_api_key() -> str:
    """Use the host's key if configured, otherwise ask the visitor for theirs."""
    try:
        return st.secrets["GOOGLE_MAPS_API_KEY"]
    except (KeyError, FileNotFoundError):
        return st.sidebar.text_input("Google Street View API key", type="password")


def confidence_slider(default: int) -> float:
    return st.sidebar.slider("Select minimum confidence", 50, 100, default) / 100


def show_prediction(image: Image.Image, confidence: float):
    original, predicted = st.columns(2)
    original.image(image, caption="Actual image", width=600)
    with st.spinner("Detecting fibre poles..."):
        detections = detect(image, confidence)
    predicted.image(
        draw_detections(image, detections),
        caption=f"{len(detections)} fibre pole(s) detected",
        width=600,
    )


def image_page():
    st.write("Upload an image, ideally at least 612 x 612, to check it for fibre poles.")
    uploaded = st.sidebar.file_uploader("Upload image", type=["png", "jpg", "jpeg"])
    confidence = confidence_slider(80)
    if uploaded and st.button("Run Prediction"):
        try:
            image = Image.open(uploaded).convert("RGB")
        except (UnidentifiedImageError, OSError):
            st.error("This image could not be read.")
            return
        show_prediction(image, confidence)


def location_page():
    st.write("Check a single location for fibre poles using Google Street View.")
    api_key = get_api_key()
    lat_long = st.sidebar.text_input("Coordinates", placeholder="latitude, longitude")
    heading = st.sidebar.radio("Select heading", [0, 90, 180, 270], horizontal=True)
    fov = st.sidebar.radio("Select field of view", [90, 120], horizontal=True)
    confidence = confidence_slider(80)
    if not st.sidebar.button("Check location", disabled=not api_key):
        return
    try:
        lat, lng = (float(value) for value in lat_long.split(","))
    except ValueError:
        st.warning("Enter the coordinates as latitude, longitude.")
        return
    try:
        images = fetch_images([(lat, lng)], [heading], fov, api_key)
    except StreetViewError as error:
        st.error(str(error))
        return
    if images:
        show_prediction(images[0]["image"], confidence)
    else:
        st.warning("No Street View image found at this location.")


def run_area_detection(polygon, samples: int, confidence: float, api_key: str) -> dict:
    with st.status("Running detection...") as status:
        status.update(label="Sampling road locations...")
        locations = sample_locations(polygon, samples)
        status.update(label="Downloading Street View images...")
        images = fetch_images(locations, AREA_HEADINGS, 90, api_key)
        detected = set()
        for i, item in enumerate(images, 1):
            status.update(label=f"Checking image {i} of {len(images)}...")
            if detect(item["image"], confidence):
                detected.add(item["location"])
        status.update(label="Detection complete", state="complete")
    return {
        "checked": len({item["location"] for item in images}),
        "detected": sorted(detected),
    }


def area_detection(get_polygon, result_key: str, ready: bool = True):
    """Run detection on demand. Results are kept so that a rerun doesn't refetch images."""
    api_key = get_api_key()
    samples = st.sidebar.slider("Locations to sample", 5, 50, 25)
    confidence = confidence_slider(50)
    if st.button("Sample and Run Detection", disabled=not (api_key and ready)):
        st.session_state.pop(result_key, None)
        try:
            st.session_state[result_key] = run_area_detection(
                get_polygon(), samples, confidence, api_key
            )
        except (ValueError, StreetViewError) as error:
            st.error(str(error))
        except Exception as error:  # OpenStreetMap lookups can fail in many ways
            st.error(f"Could not sample this area ({type(error).__name__}).")
    if not api_key:
        st.info("Enter a Google Street View API key in the sidebar to run detection.")

    result = st.session_state.get(result_key)
    if not result:
        return
    if not result["checked"]:
        st.warning("No Street View images found in this area.")
        return
    st.success(f"Fibre poles found at {len(result['detected'])} of {result['checked']} locations.")
    if result["detected"]:
        st.dataframe([{"latitude": lat, "longitude": lng} for lat, lng in result["detected"]])
        st.download_button(
            "Download location data",
            json.dumps(result["detected"]),
            file_name="locations_detect.json",
            mime="application/json",
        )


def area_page():
    st.write("Upload a KML file containing a polygon to check locations inside it.")
    kml = st.file_uploader("Upload KML file", type=["kml"])
    area_detection(lambda: polygon_from_kml(kml.getvalue()), "area_result", ready=kml is not None)


def map_page():
    st.write("Draw a polygon or rectangle on the map to check locations inside it.")
    place = st.sidebar.text_input("Center map on", placeholder="address, city, country")
    try:
        center = geocode_location(place or "New York")
    except Exception:
        st.warning("That place could not be found. Showing New York instead.")
        center = (40.7128, -74.0060)
    output = st_folium(
        drawing_map(center), width=1000, height=500, key="map", returned_objects=["all_drawings"]
    )
    area_detection(lambda: polygon_from_drawings(output.get("all_drawings")), "map_result")


PAGES = {"Image": image_page, "Location": location_page, "area": area_page, "map": map_page}

st.set_page_config(page_title="Fibre Pole Detector", layout="wide")
st.title("Streetview Fibre Pole Object Detection")
st.sidebar.title("Object Detection")
PAGES[st.sidebar.selectbox("Menu", list(PAGES))]()
show_about()
