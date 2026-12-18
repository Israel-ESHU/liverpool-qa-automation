import json
import pathlib

DATA_DIR = pathlib.Path(__file__).resolve().parent.parent / "data"


def load_products() -> list[dict]:
    with open(DATA_DIR / "products.json", encoding="utf-8") as fh:
        return json.load(fh)


def product(product_id: str) -> dict:
    return next(p for p in load_products() if p["id"] == product_id)
