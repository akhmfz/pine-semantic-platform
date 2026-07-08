"""Programmatic version access."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
VERSION_FILE = HERE / 'version.json'


def get_version() -> dict:
    with open(VERSION_FILE) as f:
        return json.load(f)


def version_string() -> str:
    return get_version().get('version', '0.0.0')


def api_version() -> str:
    return get_version().get('api', '0.0')


def main():
    print(version_string())


if __name__ == '__main__':
    main()
