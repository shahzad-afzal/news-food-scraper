import scrapy
from urllib.parse import urljoin
from datetime import datetime
from foodwine_scraper.items import FoodwineScraperItem

class FoodSpider(scrapy.Spider):
    name = "food"
    allowed_domains = ["theglobeandmail.com"]
    start_urls = ["https://www.theglobeandmail.com/life/food-and-wine/"]

    def parse(self, response):
        self.logger.info(f"Currently scraping page: {response.url}")

        # Collect article links (headline + grid cards)
        links = response.css(
            "article>div>h2>a.tgam-card-headline__link::attr(href),""div>div>a.c-card__grid::attr(href)"
        ).getall()

        if not links:
            self.logger.info("No article links found on this page.")
            return
        
        for link in links:
        
            full_url = urljoin(response.url, link)
            self.logger.info(f"Sending request for article: {link}")
            yield scrapy.Request(full_url, callback=self.parse_detail)
       # pagination
        next_page = response.css("div .eWvkZG+a::attr(href)").get()
        if next_page:
            next_page_url = urljoin(response.url, next_page)
            self.logger.info(f"Moving to next page: {next_page_url}")
            yield response.follow(next_page, callback=self.parse)
        else:
                self.logger.info("No more pages. Scraping complete.")

        

    def parse_detail(self, response):
        self.logger.info(f"Extracting article: {response.url}")

        item = FoodwineScraperItem()

        # Title extraction (primary + fallback)
        item["title"] = response.css("div h1.c-primary-title::text,""div>div>span+h1.HeaderContent__StyledHeadline-sc-ykvukz-1::text"
                ).get()

        # Author extraction (multiple fallbacks)
        author = response.css("section>div .c-article-meta__author-info > a::text,""section>div a.BylineWithBeats__StyledBylineLink-sc-ydj24s-1::text,""div>span.BylineWithBeats__StyledByline-sc-ydj24s-0::text,""div>div.c-article-meta__bylines>a::text,""div>div.c-article-meta__author-info>a.BylineWithBeats__StyledBylineLink-sc-ydj24s-1::text" ).get()

        if author:
            author = author
        else:
            self.logger.warning(f"No author found for: {response.url}")

        item["author"] = author

        # Published date (ISO format, clean)
        date_text = response.css("time::attr(datetime)").get()
        if date_text:
            try:
                parsed_date = datetime.fromisoformat(date_text.replace("Z", "+00:00"))
                item["date"] = parsed_date .date().isoformat()
                 
            except ValueError:
                item["date"] = date_text
        else:
            item["date"] = None

        # Article text (all paragraphs merged)
        item["text"] = " ".join(response.css("div ~ p::text").getall())

        yield item