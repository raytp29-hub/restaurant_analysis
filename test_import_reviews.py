import json
from sqlalchemy import create_engine
from scripts.check_candidates import match
from scripts.import_reviews import load


def test_import():
    feed=[{"source_url":"https://www.tripadvisor.it/Restaurant_Review-g2-d123-Reviews-Name.html",
           "reviews":[{"text":"Ottimo!","date":"2026-03-05"},{"text":"ottimo! "},
                      {"text":"Centro"},{"text":"Bad","date":"err"}]},
          {"source_url":"https://unrelated.org/-d123-","reviews":[{"text":"Bad"}]},
          {"dish_name":"Pizza"}]
    with create_engine("sqlite://").begin() as conn:
        sql=conn.exec_driver_sql
        sql("CREATE TABLE restaurants(id int,source_url text)")
        sql("INSERT INTO restaurants VALUES (1,'https://tripadvisor.com/-d123-abc')")
        sql("CREATE TABLE reviews(restaurant_id int, review_text text, review_date date, sentiment_score float, source text)")
        assert load(conn,feed)==dict(received=5,scored=1,duplicates=1,invalid=1,unmatched=1,would_insert=2)
        assert sql("select count(*) from reviews").scalar()==0
        assert load(conn,feed,True)["inserted"]==2
        assert load(conn,feed,True)["inserted"]==0
        assert sql("select restaurant_id,sentiment_score from reviews order by review_text").all()==[(1,None),(1,1)]
        sql("INSERT INTO restaurants VALUES (2,'https://tripadvisor.com/-d123-other')")
        assert load(conn,feed)["unmatched"]==5


def test_match():
    rows=[dict(fonte="a",nome="Caffè Blu",lat=37,lon=15)]
    def place(y):
        return json.dumps(dict(id="b",geometry=dict(coordinates=[15,y]),
            properties=dict(names=dict(primary="Caffe Blu"),sources=[dict(dataset="meta")])))
    assert len(match(rows,[place(37),place(38)],{})["a"])==1
