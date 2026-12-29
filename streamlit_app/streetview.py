"""Google Street View Static API client. Images are only ever held in memory."""
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO

import requests
from PIL import Image

IMAGE_URL = "https://maps.googleapis.com/maps/api/streetview"
METADATA_URL = f"{IMAGE_URL}/metadata"


class StreetViewError(Exception):
    """A request failed. Messages never include the URL, which contains the API key."""


def _get(url: str, params: dict) -> requests.Response:
    try:
        response = requests.get(url, params=params, timeout=20)
    except requests.RequestException as error:
        raise StreetViewError(f"Could not reach Street View ({type(error).__name__})") from None
    if not response.ok:
        raise StreetViewError(f"Street View returned HTTP {response.status_code}")
    return response


def find_panorama(location: tuple[float, float], api_key: str) -> dict | None:
    """Return the nearest panorama's metadata, or None. Metadata requests are free."""
    lat, lng = location
    data = _get(METADATA_URL, {"location": f"{lat},{lng}", "key": api_key}).json()
    if data["status"] == "OK":
        return data
    if data["status"] in ("ZERO_RESULTS", "NOT_FOUND"):
        return None
    raise StreetViewError(f"{data['status']}: {data.get('error_message', 'no details given')}")


def fetch_images(
    locations: list[tuple[float, float]], headings: list[int], fov: int, api_key: str
) -> list[dict]:
    """Fetch one image per heading for each distinct panorama near the locations."""
    with ThreadPoolExecutor(max_workers=8) as pool:
        found = pool.map(lambda loc: find_panorama(loc, api_key), locations)
        panoramas = {pano["pano_id"]: pano for pano in found if pano}

        def fetch(job):
            pano, heading = job
            response = _get(
                IMAGE_URL,
                {
                    "size": "640x640",
                    "pano": pano["pano_id"],
                    "heading": heading,
                    "fov": fov,
                    "pitch": 0,
                    "return_error_code": "true",
                    "key": api_key,
                },
            )
            return {
                "image": Image.open(BytesIO(response.content)).convert("RGB"),
                "location": (pano["location"]["lat"], pano["location"]["lng"]),
                "heading": heading,
            }

        return list(pool.map(fetch, [(p, h) for p in panoramas.values() for h in headings]))
