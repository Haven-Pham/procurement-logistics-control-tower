"""Download the USAID SCMS shipment file from the Internet Archive and verify it.

data.usaid.gov is offline, so the file comes from the copy the Wayback Machine took on
29 January 2025. The SHA-256 check makes every run start from the same bytes.
"""
import hashlib
import sys
import time
import urllib.request
from pathlib import Path

URL = (
    "https://web.archive.org/web/20250129185137id_/"
    "https://data.usaid.gov/api/views/a3rc-nmf6/rows.csv?accessType=DOWNLOAD"
)
SHA256 = "c9ca9530539e7dbf37b377f3fcd383e1faa81c8e41c707e280b20a485508a537"
OUT = Path(__file__).resolve().parent.parent / "data" / "raw" / "scms_delivery_history.csv"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> int:
    if OUT.exists() and sha256(OUT) == SHA256:
        print(f"{OUT.name} already present and verified")
        return 0
    OUT.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(URL, headers={"User-Agent": "procurement-logistics-control-tower"})
    for attempt in range(1, 5):
        try:
            with urllib.request.urlopen(request, timeout=180) as response:
                OUT.write_bytes(response.read())
            break
        except OSError as error:  # the archive is sometimes briefly unavailable
            print(f"attempt {attempt} failed: {error}")
            if attempt == 4:
                raise
            time.sleep(15 * attempt)
    digest = sha256(OUT)
    if digest != SHA256:
        OUT.unlink()
        print(f"checksum mismatch: got {digest}", file=sys.stderr)
        return 1
    print(f"downloaded and verified {OUT.name} ({OUT.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
