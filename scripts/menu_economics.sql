-- Diagnostic basket: one average price per course within each restaurant.
-- Only complete menus contribute. Each restaurant has equal weight.
WITH courses AS (
    SELECT restaurant_id,
           avg(price) FILTER (WHERE category = 'Antipasti') AS starter,
           avg(price) FILTER (WHERE category = 'Primi') AS first_course,
           avg(price) FILTER (WHERE category IN ('Carne', 'Pesce')) AS main_course,
           avg(price) FILTER (WHERE category = 'Dolci') AS dessert
    FROM menu_items
    WHERE price IS NOT NULL
    GROUP BY restaurant_id
), baskets AS (
    SELECT *, starter + first_course + main_course + dessert AS total
    FROM courses
)
SELECT count(*) AS priced_menus, count(total) AS complete_menus,
       round(avg(total), 2) AS mean_basket,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY total))::numeric, 2) AS median_basket,
       round(min(total), 2) AS minimum, round(max(total), 2) AS maximum
FROM baskets;
