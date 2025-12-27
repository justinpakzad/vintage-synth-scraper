from requests import Session
from vintage_synth_scraper.utils import get_html_content, get_request, clean_text


def get_synth_db_brands(session: Session) -> list[str]:
    """
    Fetch list of synth brands from synth-db.com.

    Args:
        session: Requests session for making HTTP requests

    Returns:
        List of brand names as strings
    """
    url = "http://synth-db.com/gList-temp.php?q=Brandlist"
    response = get_request(session=session, url=url)
    soup = get_html_content(response)
    brands = [a.text for a in soup.find_all("a")]
    return brands


def get_synth_db_synth_urls(session: Session) -> list[str]:
    """
    Fetch URLs for all synths across all brands.

    Args:
        session: Requests session for making HTTP requests

    Returns:
        List of full URLs to individual synth pages
    """
    urls = []
    brands = get_synth_db_brands(session)
    for brand in brands:
        url = f"http://synth-db.com/gList-temp.php?q={brand}"
        response = get_request(session=session, url=url)
        soup = get_html_content(response)
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/synths/" in href:
                full_url = f"http://synth-db.com{href}"
                urls.append(full_url)
    return urls


def get_synth_specs(session: Session, url: str) -> dict:
    """
    Get specs for a single synth.

    Args:
        session: Requests session for making HTTP requests
        url: URL to the synth detail page

    Returns:
        Dictionary mapping specification names to their values
    """
    data = {}
    response = get_request(session=session, url=url)
    html_content = get_html_content(response)
    table_rows = html_content.find_all("tr")
    for item in table_rows:
        td = item.find_all("td")
        if len(td) == 2:
            key = (
                clean_text(td[0].get_text(strip=True)).replace(":", "").strip().lower()
            )
            val = clean_text(td[1].get_text(strip=True)).strip()
            if key == "Model" and val == "General info":
                continue
            data[key] = val
    return data


def scrape_synth_db(session: Session) -> list[dict]:
    """
    Scrapes all synth URLs, then fetches specs
    for each synth.

    Args:
        session: Requests session for making HTTP requests

    Returns:
        List of dictionaries containing synth specs
    """
    data = []
    urls = get_synth_db_synth_urls(session=session)

    for url in urls:
        synth_specs = get_synth_specs(session=session, url=url)
        data.append(synth_specs)
    return data
