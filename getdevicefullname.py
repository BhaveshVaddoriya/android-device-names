import argparse
import csv
import io
import json
import os
import urllib.request
from pathlib import Path

CSV_URL = "https://storage.googleapis.com/play_public/supported_devices.csv"
JSON_FILE = Path(__file__).resolve().parent / "supported_devices.json"


def convert_csv_to_json(
    csv_url: str = CSV_URL,
    output_path: Path = JSON_FILE,
) -> dict[str, str]:
    """Download supported_devices.csv and save a {Model: Marketing Name} JSON map."""
    with urllib.request.urlopen(csv_url, timeout=60) as response:
        raw_bytes = response.read()

    text = raw_bytes.decode("utf-16")
    reader = csv.DictReader(io.StringIO(text))

    device_map: dict[str, str] = {}
    for row in reader:
        model = (row.get("Model") or "").strip()
        marketing_name = (row.get("Marketing Name") or "").strip()
        if model and marketing_name and model not in device_map:
            device_map[model] = marketing_name

    tmp_path = output_path.with_suffix(".json.tmp")
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(device_map, f, ensure_ascii=False, separators=(",", ":"))
    os.replace(tmp_path, output_path)

    return device_map


def load_devices(json_path: Path = JSON_FILE) -> dict[str, str]:
    """Load the {Model: Marketing Name} map from JSON, generating it if missing."""
    if not json_path.exists():
        return convert_csv_to_json(output_path=json_path)

    with open(json_path, "r", encoding="utf-8") as f:
        return json.load(f)


def get_device_full_name(
    model: str,
    devices: dict[str, str] | None = None,
) -> str | None:
    """Return the Marketing Name for the given device model, or None if not found."""
    query = model.strip()
    if not query:
        return None

    device_map = devices if devices is not None else load_devices()

    if query in device_map:
        return device_map[query]

    query_lower = query.casefold()
    for key, name in device_map.items():
        if key.casefold() == query_lower:
            return name

    return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Convert Google Play supported_devices.csv to JSON and look up Marketing Name by Model."
    )
    parser.add_argument(
        "model",
        nargs="?",
        help="Device model to look up (e.g. SM-S918B).",
    )
    parser.add_argument(
        "--refresh",
        action="store_true",
        help="Re-download the CSV and regenerate supported_devices.json.",
    )
    args = parser.parse_args()

    if args.refresh or not JSON_FILE.exists():
        print("Downloading and converting supported_devices.csv...")
        devices = convert_csv_to_json()
        print(f"Saved {len(devices)} devices to {JSON_FILE.name}")
    else:
        devices = load_devices()

    if args.model:
        full_name = get_device_full_name(args.model, devices)
        if full_name:
            print(full_name)
        else:
            print(f"Model '{args.model}' not found.")
        return

    if args.refresh:
        return

    while True:
        user_input = input("Enter device model (or 'q' to quit): ").strip()
        if not user_input or user_input.lower() in {"q", "quit", "exit"}:
            break
        full_name = get_device_full_name(user_input, devices)
        if full_name:
            print(f"Marketing Name: {full_name}")
        else:
            print(f"Model '{user_input}' not found.")


if __name__ == "__main__":
    main()
