from scripts.add_cuisines import plan


def test_source_only():
    rows = [(1, None), (2, " , "), (3, " Japanese, Thai, thai, "), (4, "Street   Food")]
    assert list(plan(rows, [], [])) == [(3, "Japanese"), (3, "Thai"), (4, "Street Food")]


def test_preserve_existing_and_repeat():
    rows = [(1, "pizza, Bar"), (2, "PIZZA")]
    existing = [(1, "Pizza")]
    additions = list(plan(rows, ["Pizza"], existing))
    assert additions == [(1, "Bar"), (2, "Pizza")]
    assert list(plan(rows, ["Pizza", "Bar"], existing + additions)) == []


def test_sync_in_memory():
    from sqlalchemy import create_engine
    from sqlalchemy.orm import Session
    from restaurant_scraper.database.models import Restaurant, CuisineType, RestaurantCuisine
    from scripts.add_cuisines import sync

    engine = create_engine("sqlite://")
    for model in (Restaurant, CuisineType, RestaurantCuisine):
        model.__table__.create(engine)
    with Session(engine) as session:
        session.add_all([Restaurant(name="A", cuisine_type="Thai, Cafe"), Restaurant(name="B")])
        session.commit()
        sync(session)
        assert not session.new
        assert session.query(RestaurantCuisine).count() == 0
        for _ in range(2):
            sync(session, apply=True)
            session.commit()
        assert session.query(RestaurantCuisine).count() == 2
        assert {c.name for c in session.query(CuisineType)} == {"Thai", "Cafe"}
