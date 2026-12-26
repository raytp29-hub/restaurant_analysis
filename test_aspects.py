from restaurant_scraper.aspects import Menu, analyze
from scripts.review_insights import report

MENU = Menu([(1,"Pasta alla Norma","Primi"),(2,"Tiramisù","Dolci")])


def test_separate_opinions():
    r=analyze("La Norma è ottima, ma il servizio è lento. Prezzi onesti e ambiente rumoroso.", MENU)
    assert r["aspetto","Cibo"]=="positivo"
    assert r["aspetto","Servizio"]=="negativo"
    assert r["aspetto","Prezzo"]=="positivo"
    assert r["aspetto","Ambiente"]=="negativo"
    assert r["piatto","Pasta alla Norma",1,"Norma","menu"]=="positivo"


def test_english():
    r=analyze("Delicious tiramisu but not very friendly staff. Lovely atmosphere, expensive!",MENU)
    assert r["aspetto","Servizio"]=="negativo"
    assert r["aspetto","Ambiente"]=="positivo"
    assert r["aspetto","Prezzo"]=="negativo"
    assert r["piatto","Tiramisù",2,"Tiramisù","menu"]=="positivo"


def test_ambiguity_and_absence():
    m=Menu([(3,"Carbonara","Primi"),(4,"Spaghetti alla Carbonara","Primi")])
    r=analyze("Carbonara e cannoli",m)
    assert r["piatto","Carbonara",None,"Carbonara","ambiguo"]=="non valutato"
    assert r["piatto","Cannolo",None,"Cannolo","solo ricetta"]=="non valutato"
    assert not analyze("Tutto nella norma",MENU)
    assert not analyze("Carbonara di mare",m)


def test_dish_without_opinion():
    r=analyze("Ho preso il tiramisù. Servizio impeccabile.",MENU)
    assert r["aspetto","Cibo"]=="non valutato"


def test_per_review():
    totals,rows,details=report([(1,42,"Norma","Primi")],
        [(1,1,"Norma ottima. Norma pessima."),(1,2,"norma ottima. norma pessima."),
         (1,3,"Staff friendly"),(2,4,"Norma buona"),(3,5,None)])
    assert totals=={1:2,2:1}
    dish=next(r for r in rows if r[0]==1 and r[1]=="piatto")
    assert dish[6:]==[2,1,.5,0,0,1,0]
    assert any(r[0]==2 and r[6]=="solo ricetta" for r in details)


def test_complete_dish_precedes_shorter_name():
    menu=Menu([(1,"Tataki di manzo","Carne"),(2,"Tataki di manzo con latte, ciliegie e noci","Carne")])
    result=analyze("Tataki di manzo con latte, ciliegie e noci ottimo, servizio lento",menu)
    assert result["piatto","Tataki di manzo con latte, ciliegie e noci",2,"","menu"]=="positivo"
    assert result["aspetto","Servizio"]=="negativo"
    assert not any(key[0]=="piatto" and key[2]==1 for key in result)
