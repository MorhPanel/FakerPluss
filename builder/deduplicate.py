from audit import read_json, read_locales
from publish import publish
from quality import DATA


def main() -> None:
    previous = read_json(DATA / "manifest.json")
    publish(
        read_locales(DATA / "locales"),
        previous["raw_records_processed"],
        expected=set(previous["countries"]),
    )


if __name__ == "__main__":
    main()
