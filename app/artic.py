import httpx

ARTIC_BASE_URL = "https://api.artic.edu/api/v1"

_artwork_cache: dict[str, dict | None] = {}

class ArticAPIError(Exception):
    """
    Raised when the Art Institute API is unavailable
    or returns an unexpected error.
    """


async def get_artwork(external_id: str) -> dict | None:
    """
    Fetch a single artwork by ID from the Art Institute API.

    Returns:
        dict: the artwork data (id, title) if it exists.
        None: if the artwork does not exist (HTTP 404).

    Raises:
        ArticAPIError: if the API is unreachable or returns an error.
    """
    url = f"{ARTIC_BASE_URL}/artworks/{external_id}"
    if external_id in _artwork_cache:
        return _artwork_cache[external_id]

    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                url, params={"fields": "id,title"}, timeout=10.0
            )
    except httpx.RequestError as exc:
        raise ArticAPIError(f"Art Institute API is unreachable: {exc}") from exc

    if response.status_code == 404:
        _artwork_cache[external_id] = None
        return None
    if response.status_code != 200:
        raise ArticAPIError(
            f"Art Institute API returned status {response.status_code}"
        )

    data = response.json().get("data")
    if not data:
        _artwork_cache[external_id] = None
        return None
    _artwork_cache[external_id] = data
    return data
