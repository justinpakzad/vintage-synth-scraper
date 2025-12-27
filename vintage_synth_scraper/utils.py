import unicodedata
import json
from requests import Session, Response
from bs4 import BeautifulSoup


def get_request(session: Session, url: str, params: dict | None = None):
    """
    Make GET request and return the response.

    Args:
        session: Requests session for making HTTP requests
        url: Target URL to request
        params: Optional query parameters as a dictionary

    Returns:
        Response object from the request, or None if request fails
    """
    try:
        response = session.get(url=url, params=params)
        response.raise_for_status()
        return response
    except Exception as e:
        print(str(e))


def get_html_content(response: Response) -> BeautifulSoup:
    """
    Parse HTML content from a response object.

    Args:
        response: HTTP response object containing HTML content

    Returns:
        BeautifulSoup object for parsing HTML
    """
    html_content = response.content
    soup = BeautifulSoup(html_content, "html.parser")
    return soup


def clean_text(text: str) -> str:
    """
    Normalize Unicode text to ASCII by removing non-ASCII characters.

    Args:
        text: Unicode string to clean

    Returns:
        ASCII-only string with special characters removed or converted
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    return ascii_text


def write_data_to_json(file_path: str, data: list[dict]) -> None:
    """
    Write data to JSON.

    Args:
        file_path: Output file path
        data: List of dictionaries

    Returns:
       None
    """
    try:
        with open(file_path, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(str(e))
