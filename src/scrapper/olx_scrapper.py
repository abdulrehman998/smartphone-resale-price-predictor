import json
import os
import re
import time
from pathlib import Path

import pandas as pd
import requests

ENDPOINT = "https://search.olxpk.net/_msearch?filter_path=took%2C*.took%2C*.suggest.*.options.text%2C*.suggest.*.options._source.*%2C*.hits.total.*%2C*.hits.hits._source.*%2C*.hits.hits._score%2C*.hits.hits.highlight.*%2C*.error%2C*.aggregations.*.buckets.key%2C*.aggregations.*.buckets.doc_count%2C*.aggregations.*.buckets.complex_value.hits.hits._source%2C*.aggregations.*.filtered_agg.facet.buckets.key%2C*.aggregations.*.filtered_agg.facet.buckets.doc_count%2C*.aggregations.*.filtered_agg.facet.buckets.complex_value.hits.hits._source"

HEADERS = {
    "accept": "*/*",
    "accept-language": "en-GB,en-US;q=0.9,en;q=0.8",
    "content-type": "application/x-ndjson",
    "origin": "https://www.olx.com.pk",
    "priority": "u=1, i",
    "referer": "https://www.olx.com.pk/",
    "sec-ch-ua": ('"Chromium";v="158", "Not.A/Brand";v="24", "Google Chrome";v="158"'),
    "sec-ch-ua-mobile": "?1",
    "sec-ch-ua-platform": '"Android"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "cross-site",
    "user-agent": (
        "Mozilla/5.0 (Linux; Android 16; Pixel 10) AppleWebKit/537.36 (KHTML,"
        " like Gecko) Chrome/158.0.0.0 Mobile Safari/537.36"
    ),
}

BASE_DIR = Path(__file__).resolve().parents[2]
OUTPUT_CSV = str(BASE_DIR / "data" / "olx" / "olx_raw.csv")


def build_ndjson(offset=0, page_size=32):
    """Builds the 3-query NDJSON request payload with dynamic offset."""
    header1 = json.dumps({"index": "olx-pk-production-ads-en"})
    query1 = json.dumps(
        {
            "from": 0,
            "size": 0,
            "track_total_hits": False,
            "query": {"bool": {"must": [{"term": {"category.externalID": "1453"}}]}},
        }
    )

    header2 = json.dumps({"index": "olx-pk-production-ads-en"})
    query2 = json.dumps(
        {
            "from": offset,
            "size": page_size,
            "track_total_hits": 10000,
            "query": {"bool": {"must": [{"term": {"category.externalID": "1453"}}]}},
            "sort": [
                {"productScore": {"order": "desc"}},
                {"timestamp": {"order": "desc"}},
                {"id": {"order": "desc"}},
            ],
        }
    )

    header3 = json.dumps({"index": "olx-pk-production-ads-en"})
    query3 = json.dumps(
        {
            "from": 0,
            "size": 0,
            "track_total_hits": 10000,
            "query": {
                "function_score": {
                    "random_score": {"seed": 2026112613},
                    "query": {
                        "bool": {
                            "must": [
                                {"term": {"category.externalID": "1453"}},
                                {"terms": {"extraFields.delivery": ["yes"]}},
                                {"term": {"location.externalID": "1000001"}},
                            ]
                        }
                    },
                }
            },
            "sort": ["_score"],
        }
    )

    return f"{header1}\n{query1}\n{header2}\n{query2}\n{header3}\n{query3}\n"


def parse_hits(hits):
    records = []
    for hit in hits:
        src = hit.get("_source", {})
        extra = src.get("extraFields", {})

        # Extract Price (PKR)
        price = extra.get("price")
        if not price or price <= 0:
            price = src.get("price")

        # Filter out obvious placeholder spam or zero prices
        if not price or price < 5000 or price > 1500000:
            continue

        # Raw User-Submitted Text
        raw_title = src.get("title", "")
        raw_description = src.get("description", "")

        # Standardized Metadata
        make = extra.get("make")
        model = extra.get("model")
        condition = extra.get("new_used")
        pta_status = extra.get("pta_approved")

        # Location Information
        loc_lvl2 = src.get("location.lvl2", {})
        city = loc_lvl2.get("name") if isinstance(loc_lvl2, dict) else None
        if not city:
            loc_list = src.get("location", [])
            city = loc_list[-1].get("name") if loc_list else None

        geography = src.get("geography", {})
        lat = geography.get("lat")
        lng = geography.get("lng")

        # Feature Extraction from Combined Text
        full_text = f"{raw_title} {raw_description}".lower()

        # Battery Health
        bh_match = re.search(
            r"(\b[6-9]\d|100)\s*(?:%|\s*bh|\s*health|\s*better?y)", full_text
        )
        battery_health = int(bh_match.group(1)) if bh_match else None

        # Battery Cycle Count
        cycle_match = re.search(r"(\d{1,4})\s*(?:cycle|cycl)", full_text)
        cycle_count = int(cycle_match.group(1)) if cycle_match else None

        # Storage Tier
        storage_match = re.search(
            r"\b(32|64|128|256|512)\s*(?:gb)?\b|1\s*tb", full_text
        )
        if storage_match:
            val = storage_match.group(0).replace(" ", "").lower()
            storage_gb = 1024 if "tb" in val else int(re.sub(r"\D", "", val))
        else:
            storage_gb = None

        # Market Indicators
        is_jv = int(bool(re.search(r"\bjv\b|\bgevey\b", full_text)))
        is_repaired = int(
            bool(
                re.search(
                    r"\b(display|screen|battery|back)\s*(changed|change|replaced|break)\b",
                    full_text,
                )
            )
        )

        records.append(
            {
                "ad_id": src.get("id"),
                "make": make,
                "model": model,
                "condition": condition,
                "pta_approved": 1 if pta_status == "yes" else 0,
                "city": city,
                "latitude": lat,
                "longitude": lng,
                "storage_gb": storage_gb,
                "battery_health": battery_health,
                "cycle_count": cycle_count,
                "is_jv": is_jv,
                "hardware_repaired": is_repaired,
                "raw_title": raw_title,
                "raw_description": raw_description,
                "created_at_epoch": src.get("createdAt"),
                "price_pkr": float(price),
            }
        )
    return records


def scrape_olx(target_records=5000, batch_size=32, max_age_hours=24):
    os.makedirs(os.path.dirname(OUTPUT_CSV), exist_ok=True)
    total_scraped = 0
    offset = 0

    if os.path.exists(OUTPUT_CSV):
        age_seconds = time.time() - os.path.getmtime(OUTPUT_CSV)
        if age_seconds > max_age_hours * 3600:
            os.remove(OUTPUT_CSV)
            print(
                f"Existing CSV is older than {max_age_hours} hours "
                f"({age_seconds / 3600:.1f}h). Deleted and starting a fresh scrape."
            )
        else:
            existing_df = pd.read_csv(OUTPUT_CSV)
            total_scraped = len(existing_df)
            offset = total_scraped
            print(
                f"Resuming scrape. Found {total_scraped} existing records. Starting from"
                f" offset {offset}..."
            )

    session = requests.Session()
    session.headers.update(HEADERS)

    while total_scraped < target_records:
        payload = build_ndjson(offset=offset, page_size=batch_size)
        try:
            resp = session.post(ENDPOINT, data=payload, timeout=12)
            if resp.status_code != 200:
                print(
                    f"HTTP {resp.status_code} at offset {offset}. Backing off 5"
                    " seconds..."
                )
                time.sleep(5)
                continue

            data = resp.json()
            hits = data.get("responses", [{}])[1].get("hits", {}).get("hits", [])
            if not hits:
                print("No more hits returned from API. Reached catalog boundary.")
                break

            parsed_rows = parse_hits(hits)
            if parsed_rows:
                df_batch = pd.DataFrame(parsed_rows)
                header_needed = not os.path.exists(OUTPUT_CSV)
                df_batch.to_csv(OUTPUT_CSV, mode="a", index=False, header=header_needed)

                total_scraped += len(parsed_rows)
                print(
                    f"[{total_scraped}/{target_records}] Offset {offset}:"
                    f" +{len(parsed_rows)} valid records."
                )

            offset += batch_size
            time.sleep(1.0)

        except requests.exceptions.RequestException as e:
            print(f"Network error at offset {offset}: {e}. Retrying in 4 seconds...")
            time.sleep(4)

    print(f"\nCollection finished. Total rows saved: {total_scraped}")


if __name__ == "__main__":
    scrape_olx(target_records=25000, batch_size=32)
