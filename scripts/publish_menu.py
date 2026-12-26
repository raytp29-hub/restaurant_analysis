"""Publish ticket and ingredient features to a dedicated PostgreSQL reporting table."""
from scripts.menu_scenarios import main as generate
from scripts.food_cost import build, read
from restaurant_scraper.database.connection import engine
from sqlalchemy import text


def main():
    generate()
    build()
    tickets = {(r["id"],r["scenario"]):r for r in read("ticket")}
    profiles = {(r["id"],r["scenario"]):r for r in read("deperibilita_scenari")}
    rows = []
    for (rid,mode),r in tickets.items():
        if mode != "esempio":
            continue
        row = dict(id=int(rid),Restaurant=r["locale"],Prob=round(float(r["ticket_eur"])*100),
                   FullTicket=round(float(tickets[rid,"completo"]["ticket_eur"])*100))
        for prefix,kind in [("O","osservato"),("E","esteso")]:
            p = profiles[rid,kind]
            for label,key in zip(("High","Single","Count","Reuse"),("alta","singoli_alta","ingredienti","riutilizzati")):
                row[prefix+label] = int(p[key])
        rows.append(row)
    if not rows:
        raise ValueError("Empty reporting dataset")
    columns = list(rows[0])
    names = ",".join(f'"{k}"' for k in columns)
    values = ",".join(":"+k for k in columns)
    schema = ",".join(f'"{k}" integer NOT NULL' for k in columns[2:])
    with engine.begin() as conn:
        conn.exec_driver_sql("SET LOCAL lock_timeout='5s'")
        exists = conn.exec_driver_sql("SELECT to_regclass('public.me_menu_report')").scalar()
        if exists and conn.exec_driver_sql("SELECT obj_description('public.me_menu_report'::regclass)").scalar() != "Managed by scripts.publish_menu":
            raise ValueError("Unmanaged table")
        conn.exec_driver_sql(f'CREATE TABLE IF NOT EXISTS public.me_menu_report (id integer primary key, "Restaurant" text NOT NULL,{schema})')
        conn.exec_driver_sql("COMMENT ON TABLE public.me_menu_report IS 'Managed by scripts.publish_menu'")
        conn.exec_driver_sql("LOCK TABLE public.me_menu_report IN EXCLUSIVE MODE")
        conn.exec_driver_sql("DELETE FROM public.me_menu_report")
        conn.execute(text(f"INSERT INTO public.me_menu_report ({names}) VALUES ({values})"),rows)
        assert conn.exec_driver_sql("SELECT count(*) FROM public.me_menu_report").scalar_one()==len(rows)
    print("Published",len(rows))


if __name__ == "__main__":
    main()
