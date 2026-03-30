import time
import httpx
from selectolax.parser import HTMLParser
from urllib.parse import urljoin
import urllib.request
from dataclasses import dataclass, asdict

# get boilerplate html parsing code from karkkainen_scraper.py if needed

@dataclass
class Product:
    title: str | None
    price: float | None
    shop: str | None
    oldPrice: float | None
    basePriceText: str | None
    percentageDiscount: int | None
    stockAvailability: str | None
    imageUrl: str | None


def get_lidl_json(url, **kwargs): #GET request for url, returns html or False for error
    headers = {
        "User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:142.0) Gecko/20100101 Firefox/142.0",
        "Host": "www.lidl.fi",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:142.0) Gecko/20100101 Firefox/142.0",
        "Accept": "application/mindshift.search+json;version=2",
        "Accept-Language": "fi-FI,fi;q=0.8,en-US;q=0.5,en;q=0.3",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Referer": "https://www.lidl.fi/c/ruoka-ja-juoma/s10068374?offset=0",
        "Connection": "keep-alive",
        "Cookie": "OptanonConsent=isGpcEnabled=0&datestamp=Sat+Sep+12+2025+10%3A06%3A22+GMT%2B0300+(It%C3%A4-Euroopan+kes%C3%A4aika)&version=202505.2.0&browserGpcFlag=0&isIABGlobal=false&hosts=&consentId=2654ecdc-fb08-442f-b77f-92d8fd996ad8&interactionCount=1&isAnonUser=1&landingPath=NotLandingPage&groups=C0001%3A1%2CC0002%3A0%2CC0003%3A0%2CC0004%3A0&AwaitingReconsent=false; LidlID=9822c268-7f5e-4ad0-bf3d-ae9ae9b79d6f; i18n_redirected=fi_FI; ar=ar%3D5%3BEntityID%3D244%3Bzip%3D33720%3Bcity%3DTampere%3Bstreet%3DInsin%C3%B6%C3%B6rinkatu%2023%3BnfPromo%3Dfalse%3Bnf%3Dfalse; wh=5; st=244; zn=1; stgcct=1757158240131",
        "Sec-Fetch-Dest": "empty",
        "Sec-Fetch-Mode": "cors",
        "Sec-Fetch-Site": "same-origin",
        "Priority": "u=4",
        "TE": "trailers"
               }

    response = httpx.get(url,headers=headers,follow_redirects=True)
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            print(f"Error response {exc.response.status_code} while requesting {exc.request.url!r}. Forbidden gateway")
        elif exc.response.status_code == 404:
            print(f"Error response {exc.response.status_code} while requesting {exc.request.url!r}.")
        return False
    json = response.json()
    return json

def safe_get(d, keys, **kwargs):
    """
    Safely get a nested value from a dictionary.
    Returns None if any key along the path is missing.
    Tries alternative route if there is one
    """
    original_d = d
    for key in keys:
        try:
            if isinstance(d, list) and isinstance(key, int):
                d = d[key]
            elif isinstance(d, dict):
                d = d.get(key)
            else:
                d = None
                break
        except (IndexError, KeyError, TypeError):
            d = None
            break
        if d is None:
            break
    if d == None and kwargs.get("alt"):
        return safe_get(original_d, kwargs.get("alt"))
    else:
        return d

def parse_product(product):
    new_product = Product(
    title = safe_get(product, ["gridbox", "data", "keyfacts", "fullTitle"]),
    price = safe_get(product, ["gridbox", "data", "price", "price"],alt=["gridbox", "data", "lidlPlus", 0, "price", "price"]),
    shop = "Lidl",
    oldPrice = safe_get(product, ["gridbox", "data", "price", "oldPrice"],alt=["gridbox", "data", "lidlPlus", 0, "price", "oldPrice"]),
    basePriceText = safe_get(product, ["gridbox", "data", "price", "basePrice", "text"],alt=["gridbox", "data", "lidlPlus", 0, "price", "basePrice", "text"]),
    percentageDiscount = safe_get(product, ["gridbox", "data", "price", "discount", "percentageDiscount"]),
    stockAvailability = safe_get(product, ["gridbox", "data", "stockAvailability", "badgeInfo", "badges", 0, "text"]),
    imageUrl = safe_get(product,["gridbox","data","image"])
)
    return new_product

def extract_text(html,selector:str,**args): #not used with current setup
    try:
        return html.css_first(selector).text()
    except AttributeError:
        if args:
            return extract_text(html,args["args"]) # doesn't work for more than 1 args value
        None

def parse_page(html): # given html from get_html(url), handles the parsing from html -> usable information
    products = html.css("div[class |= product-grid-box]") #divs with class that contains product-grid-box
    for product in products:
        product_name = product.css_first("div.product-grid-box__title")
        product_price = product.css_first("div.ods-price__value")
        yield [product_name,product_price]

def download_image(product): # requires whole product to work
    file_name = f"./images/{product['title']}.png"
    if product["imageUrl"] == None:
        print(f"Could not print image for {product['title']}")
    else:
        urllib.request.urlretrieve(product["imageUrl"],file_name)
        print(f"Successfuly saved image for {product['title']}")



def scrape():
    offset = 0
    fetch_size = 100
    for i in range(1,3):
        lidl_url = f"https://www.lidl.fi/q/api/search?offset={offset}&fetchsize={fetch_size}&locale=fi_FI&assortment=FI&version=2.1.0&category.id=10068374"
        print(f"lidl offset {offset} and fetch size {fetch_size} is printed next")
        page_json = get_lidl_json(lidl_url)
        if page_json == False:
            return
        products = page_json["items"]
        for product in products:
            yield asdict(parse_product(product)) # dictionary (JSON-like) output
        time.sleep(0.5)
        offset += fetch_size


if __name__ == "__main__":
    data = scrape()
    for product in data:
        print(product)
        download_image(product)


# Hyödyllisiä linkkejä
#  https://www.youtube.com/watch?v=DHvzCVLv_FA&t=98s
#  https://selectolax.readthedocs.io/en/latest/parser.html#selectolax.parser.HTMLParser.css_matches
#  https://www.w3schools.com/cssref/css_selectors.php

# Plan lidlin scraperiin:
# käytä lidlin omaa nuxt.js api:ta