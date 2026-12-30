import json
from pathlib import Path

import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError
from streamlit_folium import st_folium

from about import show_about
from detector import detect, draw_detections
from extract_from_area import polygon_from_drawings, polygon_from_kml, sample_locations
from map_builder import drawing_map, geocode_location
from streetview import StreetViewError, fetch_images

AREA_HEADINGS = [90, 270]
SAMPLE_DIR = Path(__file__).parent.parent / "resources" / "samples"
SAMPLE_COLUMNS = 7


def get_api_key() -> str:
    """Use the host's key if configured, otherwise ask the visitor for theirs."""
    try:
        return st.secrets["GOOGLE_MAPS_API_KEY"]
    except (KeyError, FileNotFoundError):
        api_key = st.sidebar.text_input("Google Street View API key", type="password")
    if not api_key:
        st.info(
            "This page needs your own Google Street View Static API key, from a Google Cloud "
            "project with billing enabled. Enter it in the sidebar. The Image page works without one."
        )
    return api_key


def confidence_slider(default: int, lowest: int = 50) -> float:
    return st.sidebar.slider("Select minimum confidence", lowest, 100, default) / 100


def show_prediction(image: Image.Image, confidence: float):
    original, predicted = st.columns(2)
    original.image(image, caption="Actual image", width="stretch")
    with st.spinner("Detecting fibre poles..."):
        detections = detect(image, confidence)
    predicted.image(
        draw_detections(image, detections),
        caption=f"{len(detections)} fibre pole(s) detected",
        width="stretch",
    )
    if not detections:
        st.info("No fibre poles found. Try lowering the minimum confidence in the sidebar.")


@st.cache_data(show_spinner=False)
def thumbnail(path: Path) -> Image.Image:
    return ImageOps.fit(Image.open(path).convert("RGB"), (300, 200))


def select_sample(path: Path | None):
    st.session_state["sample"] = path


def sample_gallery():
    """Show the photos listed in credits.json, so that none appears without its credit."""
    st.subheader("Try a sample")
    samples = json.loads((SAMPLE_DIR / "credits.json").read_text(encoding="utf-8"))
    for start in range(0, len(samples), SAMPLE_COLUMNS):
        columns = st.columns(SAMPLE_COLUMNS)
        for i, sample in enumerate(samples[start : start + SAMPLE_COLUMNS], start):
            path = SAMPLE_DIR / sample["file"]
            with columns[i - start]:
                st.image(thumbnail(path), alt=sample["description"])
                st.button(f"Sample {i + 1}", key=path.name, on_click=select_sample, args=(path,))
                st.caption(f"Photo: [{sample['photographer']}]({sample['source']})")


def image_page():
    st.write(
        "Pick a sample or upload your own image, ideally at least 612 x 612, "
        "to check it for fibre poles."
    )
    # Whichever was chosen last, a sample or an upload, is the one shown.
    uploaded = st.sidebar.file_uploader(
        "Upload image", type=["png", "jpg", "jpeg"], on_change=select_sample, args=(None,)
    )
    confidence = confidence_slider(50, lowest=20)
    sample_gallery()
    source = st.session_state.get("sample") or uploaded
    if not source:
        return
    try:
        # Phones store photos unrotated, with the rotation in the metadata.
        image = ImageOps.exif_transpose(Image.open(source)).convert("RGB")
    except (UnidentifiedImageError, OSError):
        st.error("This image could not be read.")
        return
    st.subheader("Result")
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
