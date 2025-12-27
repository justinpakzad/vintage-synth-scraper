import json
from requests import Session
from bs4 import BeautifulSoup
from collections import defaultdict

from vintage_synth_scraper.utils import get_html_content, get_request


def get_root_data(html_content: BeautifulSoup) -> dict:
    """
    Extract root JSON data from the Vintage Synth homepage.

    Args:
        html_content: Parsed HTML content from the homepage

    Returns:
        Dictionary containing the vsTermMenuLink data structure
    """
    container = html_content.find(
        "script", {"data-drupal-selector": "drupal-settings-json"}
    )
    data = json.loads(container.string).get("vsTermMenuLink")
    if not data:
        raise ValueError("Missing items")
    return data


def parse_manufacturers(data: dict) -> dict:
    """
    Extract manufacturer key-to-name mapping from root data.

    Args:
        data: Root data dictionary from the homepage

    Returns:
        Dictionary mapping manufacturer ids to their names
    """
    mapping = {}
    for value in data.values():
        for manufacturer in value.get("terms").values():
            mapping[manufacturer.get("key")] = manufacturer.get("title")
    return mapping


def parse_synths(data: dict, mapping: dict) -> dict:
    """
    Parse synth listings grouped by manufacturer.

    Args:
        data: Root data dictionary from the homepage
        mapping: Dictionary mapping manufacturer ids to names

    Returns:
        Dictionary with manufacturer names as keys and lists of
        synth dictionaries as values
    """
    synths_dict = defaultdict(list)
    for value in data.values():
        for manufacturer, synth in value.get("nodes").items():
            for item in synth.values():
                synths_dict[mapping.get(manufacturer)].append(item)
    return synths_dict


def get_synth_specs(session: Session, url: str) -> dict:
    """
    Get specs for a single synthesizer.

    Args:
        session: Requests session for making HTTP requests
        url: URL to the synthesizer detail page

    Returns:
        Dictionary containing specification terms/values plus any
        descriptive text
    """
    response = get_request(session=session, url=url)
    soup = get_html_content(response=response)
    specs = soup.find_all("div", {"class": "field--item"})
    data = {}
    desc = []
    for item in specs:
        spec_term = item.find("span", class_="specification-term")
        spec_value = item.find("span", class_="specification-value")
        if spec_term and spec_value:
            spec_term = spec_term.text.split("-")[0].replace(" ", "").lower()
            data[spec_term] = spec_value.text
        paragraphs = item.find_all("p")
        for p in paragraphs:
            desc.append(p.text)
        data["description"] = "\n".join(desc)
    return data


def scrape_vintage_synths(session: Session) -> list[dict]:
    """
    Orchestrate full scraping workflow for all vintage synths.

    Args:
        session: Requests session for making HTTP requests

    Returns:
        List of synth dictionaries with manufacturers and specifications
    """
    main_url = "https://www.vintagesynth.com"
    response = get_request(session=session, url=main_url)
    data = get_root_data(get_html_content(response))
    mapping = parse_manufacturers(data=data)
    synth_data = parse_synths(data=data, mapping=mapping)
    vintage_synth_data = []
    for manufacturer, value in synth_data.items():
        for val in value:
            url = val.get("url")
            synth_spec = get_synth_specs(session=session, url=url)
            synth_spec["manufacturer"] = manufacturer
            synth_spec["model"] = val.get("title").strip()
            vintage_synth_data.append(synth_spec)
    return vintage_synth_data
