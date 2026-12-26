# Scrapy Pipeline to save restaurant data to PostgreSQL
from restaurant_scraper.database.connection import SessionLocal
from restaurant_scraper.database.models import Restaurant, MenuItem
from restaurant_scraper.parsing import listing_id, update_present

# Fields refreshed on every crawl, only when the page actually provides them.
RESTAURANT_FIELDS = (
    'source_url', 'rating_avg', 'total_reviews', 'cuisine_type',
    'price_range', 'website', 'address', 'phone',
)


class PostgresPipeline:
    
    def __init__(self):
        self.session = None
        
    def open_spider(self, spider):
        self.session = SessionLocal()
        spider.logger.info("Database session opened")
    
    def close_spider(self, spider):
        if self.session:
            self.session.close()
            spider.logger.info("Database session closed")
            
    def process_item(self, item, spider):
        """Route item to correct processor"""
        if 'dish_name' in item:
            return self.process_menu_item(item, spider)
        else:
            return self.process_restaurant(item, spider)
    
    def find_restaurant(self, url, name=None, city=None):
        """Match on the TripAdvisor listing id, then on name and city."""
        wanted = listing_id(url)
        if wanted:
            found = self.session.query(Restaurant).filter(
                Restaurant.source_url.contains(f"-d{wanted}-")
            ).first()
            if found:
                return found
        if not name:
            return self.session.query(Restaurant).filter_by(source_url=url).first() if url else None
        for candidate in self.session.query(Restaurant).filter_by(name=name, city=city):
            # Same name but another listing id: a different restaurant.
            if not wanted or listing_id(candidate.source_url) in (None, wanted):
                return candidate
        return None

    def process_menu_item(self, item, spider):
        """Salva o aggiorna un piatto del menu"""
        try:
            # Trova il ristorante per URL
            restaurant = self.find_restaurant(item.get('restaurant_url'))
            
            if restaurant:
                # Cerca se il piatto esiste già
                existing = self.session.query(MenuItem).filter_by(
                    restaurant_id=restaurant.id,
                    dish_name=item.get('dish_name')
                ).first()
                
                if existing:
                    # UPDATE
                    update_present(existing, item, ('price',))
                    self.session.commit()
                    spider.logger.info(f"🔄 Updated menu item: {item.get('dish_name')}")
                else:
                    # INSERT
                    menu_item = MenuItem(
                        restaurant_id=restaurant.id,
                        dish_name=item.get('dish_name'),
                        price=item.get('price'),
                    )
                    self.session.add(menu_item)
                    self.session.commit()
                    spider.logger.info(f"🍽️ Saved menu item: {item.get('dish_name')}")
            else:
                spider.logger.warning(f"⚠️ Restaurant not found for: {item.get('dish_name')}")
        except Exception as e:
            self.session.rollback()
            spider.logger.error(f"❌ Error saving menu item: {e}")
        
        return item
    
    def process_restaurant(self, item, spider):
        """Salva o aggiorna un ristorante"""
        if not (item.get('name') or '').strip():
            spider.logger.warning(f"⚠️ Page without a name, skipped: {item.get('source_url')}")
            return item
        try:
            existing = self.find_restaurant(
                item.get('source_url'), item.get('name'), item.get('city')
            )
            
            if existing:
                update_present(existing, item, RESTAURANT_FIELDS)
                
                self.session.commit()
                spider.logger.info(f"🔄 Updated: {item['name']}")
            else:
                restaurant = Restaurant(
                    name=item.get('name'),
                    city=item.get('city'),
                    source=item.get('source'),
                    source_url=item.get('source_url'),
                    rating_avg=item.get('rating_avg'),
                    total_reviews=item.get('total_reviews'),
                    cuisine_type=item.get('cuisine_type'),
                    price_range=item.get('price_range'),
                    website=item.get('website'),
                    address=item.get('address'),
                    phone=item.get('phone'),
                )
                self.session.add(restaurant)
                self.session.commit()
                spider.logger.info(f"✅ Saved: {item['name']}")
                
        except Exception as e:
            self.session.rollback()
            spider.logger.error(f"❌ Error saving {item.get('name')}: {e}")
        
        return item
