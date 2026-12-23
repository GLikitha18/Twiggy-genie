import json
from pathlib import Path

from sqlalchemy.orm import Session

from backend.app.database import Base, SessionLocal, engine
from backend.app.models import Dish, Restaurant


DATASET_DIR = Path(__file__).resolve().parents[1] / "dataset"


def import_dataset(db: Session) -> tuple:
    restaurant_path = DATASET_DIR / "restaurants.json"
    dish_path = DATASET_DIR / "dishes.json"
    if not restaurant_path.is_file() or not dish_path.is_file():
        raise FileNotFoundError(f"Dataset files must exist in {DATASET_DIR}: restaurants.json and dishes.json")
    restaurants = json.loads(restaurant_path.read_text(encoding="utf-8"))
    dishes = json.loads(dish_path.read_text(encoding="utf-8"))
    known_ids = {row["id"] for row in restaurants}
    orphans = sorted({row["restaurant_id"] for row in dishes} - known_ids)
    if orphans:
        raise ValueError(f"Dishes refer to missing restaurant IDs: {', '.join(orphans)}")
    try:
        for row in restaurants:
            if db.get(Restaurant, row["id"]) is None:
                db.add(Restaurant(**row))
        db.flush()
        for row in dishes:
            if db.get(Dish, row["id"]) is None:
                db.add(Dish(**row))
        db.commit()
    except Exception:
        db.rollback()
        raise
    return db.query(Restaurant).count(), db.query(Dish).count()


def main():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        restaurant_count, dish_count = import_dataset(db)
        print(f"Imported dataset successfully: {restaurant_count} restaurants, {dish_count} dishes.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
