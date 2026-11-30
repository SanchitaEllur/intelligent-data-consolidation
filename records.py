"""Synthetic source records, input contract and canonical comparison fields."""
import csv
import hashlib
import random
import re
import unicodedata
from datetime import date, timedelta
from io import StringIO
from uuid import UUID

import pandas as pd

ATTRS = ["name", "city", "country", "address", "verified_id", "legal_unit"]
COLUMNS = ["record_id", "source", "updated_at", *ATTRS]
SOURCES = ["CRM", "Vendor", "Registry"]
PRIORITY = {"Registry": 3, "CRM": 2, "Vendor": 1}


def generate(seed=360):
    rng = random.Random(seed)
    roots = "Aster Birch Cedar Delta Ember Flint Grove Haven Indigo Juniper Kestrel Lumen Maple North Onyx Pine Quartz Rowan Slate Terra".split()
    trades = "Analytics Capital Dynamics Energy Finance Holdings Industries Logistics Markets Networks".split()
    cities = [("Boston", "US"), ("Austin", "US"), ("London", "GB"), ("Leeds", "GB"), ("Pune", "IN"), ("Bengaluru", "IN")]
    rows, truth = [], {}
    for i in range(400):
        brand = f"{roots[i // 20]} {trades[(i // 2) % 10]}"
        unit = ["Services", "Trading"][i % 2]
        city, country = rng.choice(cities)
        street = f"{rng.randrange(1, 400)} {rng.choice(roots)} Road"
        vid = f"SYN-{rng.randrange(10**9):09}"
        for source in rng.sample(SOURCES, 2 + int(i % 2 == 0)):
            rid = UUID(int=rng.getrandbits(128)).hex[:16]
            name = f"{brand} {unit}"
            if source != "Registry" and rng.random() < .32:
                name = rng.choice([brand, name.replace(" ", "-", 1), name[1:]])
            name += rng.choice([" Ltd.", " Limited", " LLC", " Inc"])
            fields = [name, city, country, street, vid, unit]
            if source != "Registry" and rng.random() < .15:
                fields[1] = rng.choice(cities)[0]
            for j, p in enumerate([.015, .12, .04, .19, .44, .28]):
                if rng.random() < p:
                    fields[j] = ""
            rows.append([rid, source, str(date(2024, 1, 1) + timedelta(days=rng.randrange(600))), *fields])
            truth[rid] = f"E{i:04}"
    rng.shuffle(rows)
    return pd.DataFrame(rows, columns=COLUMNS), truth


def read_csv(blob):
    if len(blob) > 4 * 1024 * 1024 or b"\x00" in blob:
        raise ValueError("Use a UTF-8 CSV of at most 4 MiB without null bytes.")
    reader = csv.reader(StringIO(blob.decode("utf-8-sig"), newline=""), strict=True)
    try:
        header = next(reader, [])
        if len(header) != len(set(header)) or len(header) > 64:
            raise ValueError("Use unique column names and at most 64 columns.")
        rows = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header) or any(len(field) > 1024 for field in row):
                raise ValueError("Every row must match the header and fields must fit 1,024 characters.")
            if len(rows) >= 1500:
                raise ValueError("Use at most 1,500 synthetic records.")
            rows.append(row)
    except csv.Error as exc:
        raise ValueError("Malformed CSV.") from exc
    frame = pd.DataFrame(rows, columns=header)
    missing = set(COLUMNS) - set(frame)
    if missing:
        raise ValueError("Missing columns: " + ", ".join(sorted(missing)))
    frame = frame[COLUMNS].apply(lambda s: s.str.strip())
    if not 1 <= len(frame) <= 1500:
        raise ValueError("Use 1 to 1,500 synthetic records.")
    if frame.record_id.eq("").any() or frame.record_id.duplicated().any():
        raise ValueError("Each record needs a unique, nonempty record_id.")
    if not frame.source.isin(SOURCES).all():
        raise ValueError("source must be CRM, Vendor or Registry.")
    if not frame.updated_at.str.fullmatch(r"\d{4}-\d{2}-\d{2}").all() or pd.to_datetime(frame.updated_at, format="%Y-%m-%d", errors="coerce").isna().any():
        raise ValueError("updated_at must be a valid YYYY-MM-DD date.")
    if frame[ATTRS].eq("").all(axis=1).any():
        raise ValueError("Every row needs at least one business attribute.")
    return frame


def spreadsheet_csv(frame):
    def cell(value):
        if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value
    return frame.map(cell).to_csv(index=False)


def fingerprint(frame):
    return hashlib.sha256(frame[COLUMNS].sort_values("record_id").to_csv(index=False).encode()).hexdigest()


def normalize(value):
    value = unicodedata.normalize("NFKD", value.casefold())
    value = "".join(c for c in value if not unicodedata.combining(c))
    return " ".join(re.findall(r"[^\W_]+", value, flags=re.UNICODE))


def canonical(row):
    fields = {k: normalize(row[k]) for k in ATTRS}
    fields["name"] = re.sub(r"(?:\s+|^)(?:ltd|limited|inc|llc)$", "", fields["name"]).strip()
    # Keep punctuation significant in verified identifiers.
    fields["verified_id"] = row["verified_id"].strip().upper()
    return fields


def quality(frame):
    return pd.DataFrame({"Field": ATTRS, "Missing": [int(frame[k].eq("").sum()) for k in ATTRS],
                         "Complete (%)": [round(100 * frame[k].ne("").mean(), 1) for k in ATTRS]})
