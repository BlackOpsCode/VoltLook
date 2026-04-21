import time
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

from data_extractor import get_processed_data
from data_obtainer import fetch_all

# --- PATH SETUP ---
BASE_DIR = Path(__file__).resolve().parent
LOG_DIR = BASE_DIR / "logs"
LOG_FILE = LOG_DIR / "brain.log"

LOG_DIR.mkdir(parents=True, exist_ok=True)

# --- LOGGING (FILE ONLY) ---
logger = logging.getLogger("Brain")
logger.setLevel(logging.INFO)
logger.propagate = False

handler = RotatingFileHandler(
    LOG_FILE,
    maxBytes=2 * 1024 * 1024,
    backupCount=2
)

formatter = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s")
handler.setFormatter(formatter)

if not logger.handlers:
    logger.addHandler(handler)


def run_pipeline():
    logger.info("=== CYCLE START ===")

    # 1. FETCH ALL DATASETS
    fetch_results = fetch_all()
    ok_count = sum(1 for ok in fetch_results.values() if ok)
    logger.info(f"Fetch summary: {ok_count}/{len(fetch_results)} datasets OK")

    if ok_count == 0:
        logger.error("Fetch step failed")
        return

    # 2. EXTRACT
    data, error = get_processed_data()
    if error:
        logger.error(f"Extract step failed: {error}")
        return

    doc_list = data.get("documents", [])
    series_list = data.get("series", [])

    if not series_list:
        logger.warning("No series found")
        return

    # 3. DOCUMENT HEALTH
    logger.info(f"Documents parsed: {len(doc_list)}")
    for d in doc_list:
        logger.info(
            f"Doc file={d.get('file', 'N/A')} "
            f"mrid={d.get('mrid', 'N/A')} "
            f"created={d.get('created', 'N/A')}"
        )

    # 4. PERFORMANCE
    perf = data.get("performance", "")
    if perf:
        for line in perf.splitlines():
            logger.info(f"[C++] {line.strip()}")

    # 5. SERIES ANALYTICS
    total_points = 0
    for s in series_list:
        points = s["points"]
        total_points += len(points)

        avg_p = sum(p["price"] for p in points) / len(points) if points else 0

        logger.info(
            f"Series file={s.get('file', 'N/A')} "
            f"id={s['id']} "
            f"{s['currency']}/{s['unit']} "
            f"Start={s['start']} "
            f"Points={len(points)} "
            f"Avg={avg_p:.2f}"
        )

    # 6. SYSTEM SUMMARY
    logger.info(
        f"SUMMARY | documents={len(doc_list)} | series={len(series_list)} | total_points={total_points}"
    )

    logger.info("=== CYCLE END ===")


def main():
    logger.info("Brain engine started (60s polling)")

    try:
        while True:
            run_pipeline()
            time.sleep(60)
    except KeyboardInterrupt:
        logger.info("Brain engine stopped")


if __name__ == "__main__":
    main()