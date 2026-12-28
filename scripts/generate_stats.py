
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape


GITHUB_USERNAME = "MarcosWinther"
GITHUB_API = "https://api.github.com"
OUTPUT_FILE = Path(__file__).resolve().parent.parent / "assets" / "stats.svg"


def github_request(endpoint):
    """Make an authenticated request to the GitHub REST API."""
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "github-profile-stats-generator",
    }

    token = os.getenv("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = Request(f"{GITHUB_API}{endpoint}", headers=headers)

    with urlopen(request, timeout=20) as response:
        return json.loads(response.read().decode("utf-8"))


def get_public_repositories():
    """Retrieve all public repositories owned by the user."""
    repositories = []
    page = 1

    while True:
        params = urlencode({
            "type": "owner",
            "per_page": 100,
            "page": page,
            "sort": "full_name",
            "direction": "asc",
        })

        data = github_request(
            f"/users/{GITHUB_USERNAME}/repos?{params}"
        )

        if not data:
            break

        repositories.extend(data)

        if len(data) < 100:
            break

        page += 1

    return repositories


def collect_statistics():
    """Collect public profile and repository statistics."""
    user = github_request(f"/users/{GITHUB_USERNAME}")
    repositories = get_public_repositories()

    total_stars = sum(
        repository.get("stargazers_count", 0)
        for repository in repositories
    )

    return {
        "repositories": len(repositories),
        "followers": user["followers"],
        "stars": total_stars,
    }


def generate_svg(statistics):
    """Build the SVG profile statistics card."""
    cards = [
        ("PUBLIC REPOSITORIES", statistics["repositories"]),
        ("FOLLOWERS", statistics["followers"]),
        ("STARS RECEIVED", statistics["stars"]),
    ]

    card_width = 160
    gap = 12
    start_x = 12

    card_elements = []

    for index, (label, value) in enumerate(cards):
        x = start_x + index * (card_width + gap)

        card_elements.append(f"""
        <rect x="{x}" y="52" width="{card_width}" height="105"
              rx="12" fill="#161b22" stroke="#30363d"/>

        <text x="{x + card_width / 2}" y="88"
              text-anchor="middle" fill="#8b949e"
              font-size="11" font-family="Arial, sans-serif">
            {escape(label)}
        </text>

        <text x="{x + card_width / 2}" y="126"
              text-anchor="middle" fill="#58a6ff"
              font-size="27" font-weight="bold"
              font-family="Arial, sans-serif">
            {value}
        </text>
        """)

    generated_at = datetime.now(timezone.utc).strftime(
        "%Y-%m-%d %H:%M UTC"
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
    width="528" height="190" viewBox="0 0 528 190"
    role="img" aria-label="GitHub profile statistics">

    <rect width="528" height="190" rx="14"
          fill="#0d1117" stroke="#30363d"/>

    <text x="12" y="30" fill="#f0f6fc"
          font-size="16" font-weight="bold"
          font-family="Arial, sans-serif">
        GitHub Statistics
    </text>

    {''.join(card_elements)}

    <text x="516" y="178" text-anchor="end"
          fill="#8b949e" font-size="9"
          font-family="Arial, sans-serif">
        Updated: {generated_at}
    </text>
    </svg>
    """


def main():
    try:
        statistics = collect_statistics()
        svg_content = generate_svg(statistics)

        OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)
        OUTPUT_FILE.write_text(svg_content, encoding="utf-8")

        print("Statistics SVG generated successfully.")
        print(f"Output: {OUTPUT_FILE}")

    except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as error:
        print(f"GitHub API request failed: {error}", file=sys.stderr)
        sys.exit(1)

    except (KeyError, TypeError, ValueError) as error:
        print(f"Invalid GitHub API response: {error}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
