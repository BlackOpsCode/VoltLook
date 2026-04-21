import subprocess
import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

# --- PATH SETUP ---
BASE_DIR = Path(__file__).resolve().parent.parent
LOG_DIR = BASE_DIR / "brain" / "logs"
LOG_FILE = LOG_DIR / "extractor.log"
CPP_BIN = BASE_DIR / "core" / "voltlook_core"

LOG_DIR.mkdir(parents=True, exist_ok=True)

# --- LOGGING ---
logger = logging.getLogger("DataExtractor")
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


def get_processed_data():
    if not CPP_BIN.exists():
        logger.error("C++ binary missing")
        return None, "missing binary"

    try:
        result = subprocess.run(
            [str(CPP_BIN)],
            capture_output=True,
            text=True,
            cwd=BASE_DIR / "core",
            check=True
        )

        lines = result.stdout.splitlines()

        data = {
            "documents": [],
            "doc_info": {},
            "series": [],
            "performance": result.stderr.strip(),
        }

        current_file = None
        current = None
        meta_pending = None

        total_points = 0

        for line in lines:
            if not line:
                continue

            if line.startswith("FILE|"):
                _, file_path = line.split("|", 1)
                current_file = file_path

            elif line.startswith("DOC|"):
                _, mrid, created = line.split("|", 2)
                doc = {
                    "file": current_file,
                    "mrid": mrid,
                    "created": created,
                }
                data["documents"].append(doc)
                data["doc_info"] = {"mrid": mrid, "created": created}

            elif line.startswith("TIME|"):
                _, ts_id, start_iso, resolution = line.split("|", 3)
                current = {
                    "file": current_file,
                    "id": ts_id,
                    "start": start_iso,
                    "resolution": resolution,
                    "business_type": "N/A",
                    "currency": "N/A",
                    "unit": "N/A",
                    "curve": "N/A",
                    "points": [],
                }
                data["series"].append(current)

            elif line.startswith("META|") and current:
                _, b_type, curr, unit, curve = line.split("|", 4)
                current["business_type"] = b_type
                current["currency"] = curr
                current["unit"] = unit
                current["curve"] = curve

            elif line.startswith("P|") and current:
                _, payload = line.split("|", 1)
                pos, price = payload.split(":", 1)
                current["points"].append({
                    "pos": int(pos),
                    "price": float(price),
                })
                total_points += 1

        logger.info(
            f"Extractor summary: files={len(data['documents'])} "
            f"series={len(data['series'])} points={total_points}"
        )

        if data["performance"]:
            for l in data["performance"].splitlines():
                logger.info(f"[C++] {l.strip()}")

        return data, None

    except subprocess.CalledProcessError as e:
        logger.error(f"C++ crash: {e.stderr}")
        return None, e.stderr

    except Exception as e:
        logger.error(f"Extractor failure: {str(e)}")
        return None, str(e)


if __name__ == "__main__":
    get_processed_data()