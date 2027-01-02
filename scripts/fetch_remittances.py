"""Download Nepal's annual remittances (% of GDP) from the World Bank API."""

from pathlib import Path

import pandas as pd
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

ROOT = Path(__file__).resolve().parents[1]

OUTPUT = (
    ROOT / "data" / "processed"
    / "nepal_remittances_pct_gdp.csv"
)

URL = (
    "https://api.worldbank.org/v2/country/NPL/"
    "indicator/BX.TRF.PWKR.DT.GD.ZS"
)


def main():
    # Retry if the World Bank server temporarily fails
    retry = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["GET"]
    )

    session = requests.Session()
    session.mount(
        "https://",
        HTTPAdapter(max_retries=retry)
    )

    print("Downloading Nepal remittance data...")

    try:
        response = session.get(
            URL,
            params={"format": "json", "per_page": 1000},
            timeout=30
        )
        response.raise_for_status()

    except requests.RequestException as error:
        raise SystemExit("World Bank API is currently unavailable.") from error

    finally:
        session.close()

    payload = response.json()

    if not isinstance(payload, list) or not (
        len(payload) > 1 and isinstance(payload[1], list)
    ):
        raise SystemExit("Unexpected API response format.")

    records = [
        {
            "year": int(item["date"]),
            "remittances_pct_gdp": float(item["value"])
        }
        for item in payload[1]
        if item.get("value") is not None
        and str(item.get("date", "")).isdigit()
    ]

    if not records:
        raise SystemExit("No data returned.")

    df = pd.DataFrame(records).sort_values("year")

    years = df["year"]
    if (years.duplicated().any() or set(range(1993, 2026)) - set(years)
            or not df["remittances_pct_gdp"].between(0, 100).all()):
        raise SystemExit("Series failed coverage, uniqueness or range checks. Existing CSV preserved.")

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT, index=False)

    print(f"Success! Saved {len(df)} records.")
    print(f"File: {OUTPUT}")


if __name__ == "__main__":
    main()
