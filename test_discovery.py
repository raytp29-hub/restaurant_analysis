from scrapy.http import HtmlResponse
from restaurant_scraper.spiders.tripadvisor_spider import TripAdvisorSpider
from scripts.calculate_sentiment import summarize, calculate_sentiment
from scripts.discover_osm import classify


def test_sentiment():
    assert calculate_sentiment("Non buono!") == 0
    assert calculate_sentiment("Great, ottimo!") == 1
    assert calculate_sentiment("Locale in centro") is None
    assert list(summarize([(1,"Ottima!"),(1,"ottima!"),(1,"x"),(2,"")])) == [[1,2,1,1]]


def test_structured_text():
    page = HtmlResponse(url="https://example.org", body=b'<script type="application/ld+json">{"@graph":[{"@type":"Restaurant","review":[{"reviewBody":"Great!"},{"reviewBody":"Great!"}]}]}</script>')
    assert list(TripAdvisorSpider.review_texts(page)) == [{"text":"Great!","date":None}]


def test_osm():
    known = [("1","pizzaria","",15,37)]
    assert classify("Pizzaria","",16,38,known)[0] == "possibile duplicato"
    assert classify("Centro","",15,37,known)[0] == "verificare"
    assert classify("Golfo","",16,38,known)[0] == "candidato"
