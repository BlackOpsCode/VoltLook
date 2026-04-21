import os
import time
import requests
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
XML_DIR = BASE_DIR / "core" / "xml"
LOG_DIR = BASE_DIR / "brain" / "logs"
LOG_FILE = LOG_DIR / "obtainer.log"

XML_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("DataObtainer")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = RotatingFileHandler(LOG_FILE, maxBytes=5 * 1024 * 1024, backupCount=3)
handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
if not logger.handlers:
    logger.addHandler(handler)

load_dotenv(BASE_DIR / ".env")
TOKEN = os.getenv("SECURITY_TOKEN")

URL = "https://web-api.tp.entsoe.eu/api"
DOMAIN = "10YRO-TEL------P"

DATASETS = {
    "prices": {
        "file": "prices.xml",
        "params": {
            "documentType": "A44",
            "processType": "A16",
            "in_Domain": DOMAIN,
            "out_Domain": DOMAIN,
            "contract_MarketAgreement.type": "A01",
        },
    },
    "load": {
        "file": "load.xml",
        "params": {
            "documentType": "A65",
            "processType": "A16",
            "outBiddingZone_Domain": DOMAIN,
            "out_Domain": DOMAIN,
        },
    },
    "generation": {
        "file": "generation.xml",
        "params": {
            "documentType": "A75",
            "processType": "A16",
            "in_Domain": DOMAIN,
        },
    },
    "flows": {
        "file": "flows.xml",
        "params": {
            "documentType": "A11",
        },
    },
    # keep for now only if you confirm a working query for it
    "reserves": {
        "file": "reserves.xml",
        "params": {
            "documentType": "A38",
            "processType": "A16",
            "in_Domain": DOMAIN,
            "out_Domain": DOMAIN,
        },
    },
}

BASE_TIME = {
    "periodStart": "202405200000",
    "periodEnd": "202405210000",
}


def fetch_dataset(name: str, cfg: dict) -> bool:
    params = dict(BASE_TIME)
    params.update(cfg["params"])
    params["securityToken"] = TOKEN

    out_file = XML_DIR / cfg["file"]

    try:
        r = requests.get(URL, params=params, timeout=15)
        logger.info(f"{name} status={r.status_code} bytes={len(r.content)}")

        if r.status_code == 200:
            out_file.write_bytes(r.content)
            if b"<TimeSeries" not in r.content and b"<Publication_MarketDocument" in r.content:
                logger.warning(f"{name} returned XML without TimeSeries")
            logger.info(f"{name} saved -> {cfg['file']}")
            return True

        if r.status_code == 429:
            logger.warning(f"{name} rate limited")
            return False

        logger.error(f"{name} API error {r.status_code}")
        logger.error(f"{name} preview={r.text[:200]}")
        return False

    except requests.exceptions.RequestException as e:
        logger.error(f"{name} network error: {e}")
        return False
    except Exception as e:
        logger.error(f"{name} unexpected error: {e}")
        return False


def fetch_all() -> dict:
    logger.info("Starting ingestion")
    results = {}

    for name, cfg in DATASETS.items():
        results[name] = fetch_dataset(name, cfg)

    ok_count = sum(1 for v in results.values() if v)
    logger.info(f"Obtainer summary: {ok_count}/{len(DATASETS)} datasets fetched")
    return results


def main():
    if not TOKEN:
        logger.critical("Missing SECURITY_TOKEN")
        return

    logger.info("ENTSO-E obtainer started")

    while True:
        fetch_all()
        time.sleep(60)


if __name__ == "__main__":
    main()