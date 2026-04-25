import requests

# Wikipedia requires a descriptive User-Agent, otherwise the API returns 403.
# See: https://meta.wikimedia.org/wiki/User-Agent_policy
WIKI_HEADERS = {
    "User-Agent": "independence_day_pm/1.0 (https://github.com/; shouei@post.bgu.ac.il)"
}

# (start_year, end_year, hebrew_name, english_wikipedia_name)
PM_TERMS = [
    (1948, 1953, "דוד בן-גוריון", "David Ben-Gurion"),
    (1954, 1955, "משה שרת", "Moshe Sharett"),
    (1955, 1963, "דוד בן-גוריון", "David Ben-Gurion"),
    (1963, 1969, "לוי אשכול", "Levi Eshkol"),
    (1969, 1974, "גולדה מאיר", "Golda Meir"),
    (1974, 1977, "יצחק רבין", "Yitzhak Rabin"),
    (1977, 1983, "מנחם בגין", "Menachem Begin"),
    (1983, 1984, "יצחק שמיר", "Yitzhak Shamir"),
    (1984, 1986, "שמעון פרס", "Shimon Peres"),
    (1986, 1992, "יצחק שמיר", "Yitzhak Shamir"),
    (1992, 1995, "יצחק רבין", "Yitzhak Rabin"),
    (1995, 1996, "שמעון פרס", "Shimon Peres"),
    (1996, 1999, "בנימין נתניהו", "Benjamin Netanyahu"),
    (1999, 2001, "אהוד ברק", "Ehud Barak"),
    (2001, 2006, "אריאל שרון", "Ariel Sharon"),
    (2006, 2009, "אהוד אולמרט", "Ehud Olmert"),
    (2009, 2021, "בנימין נתניהו", "Benjamin Netanyahu"),
    (2021, 2022, "נפתלי בנט", "Naftali Bennett"),
    (2022, 2022, "יאיר לפיד", "Yair Lapid"),
    (2022, 2030, "בנימין נתניהו", "Benjamin Netanyahu"),
]


def get_pm_name(year: int) -> tuple[str, str]:
    """Return (hebrew_name, english_name) of the PM for the given year.

    Independence Day falls in April/May, so the calendar year is used directly.
    """
    for start, end, he_name, en_name in PM_TERMS:
        if start <= year <= end:
            return he_name, en_name
    raise ValueError(f"No PM data for year {year}")


def download_pm_photo(pm_name_en: str, output_path: str):
    """Download the PM's photo from Wikipedia."""
    # Query Wikipedia for the page's main image
    params = {
        "action": "query",
        "titles": pm_name_en,
        "prop": "pageimages",
        "pithumbsize": 500,
        "format": "json",
    }
    resp = requests.get("https://en.wikipedia.org/w/api.php", params=params, headers=WIKI_HEADERS)
    resp.raise_for_status()
    pages = resp.json()["query"]["pages"]
    page = next(iter(pages.values()))

    thumb_url = page.get("thumbnail", {}).get("source")
    if not thumb_url:
        raise RuntimeError(f"No image found on Wikipedia for '{pm_name_en}'")

    img_resp = requests.get(thumb_url, headers=WIKI_HEADERS)
    img_resp.raise_for_status()
    with open(output_path, "wb") as f:
        f.write(img_resp.content)
    print(f"Saved PM photo to {output_path}")
