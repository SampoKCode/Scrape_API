import time
import httpx
from selectolax.parser import HTMLParser
from urllib.parse import urljoin

def get_html(url, **kwargs):
    headers = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:142.0) Gecko/20100101 Firefox/142.0"}
    if kwargs.get("page"):
        resp = httpx.get(url + str(kwargs.get("page")),headers=headers,follow_redirects=True)
    else:
        resp = httpx.get(url,headers=headers,follow_redirects=True)
    
    try:
        resp.raise_for_status()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 403:
            print(f"Error response {exc.response.status_code} while requesting {exc.request.url!r}. Forbidden gateway")
        elif exc.response.status_code == 404:
            print(f"Error response {exc.response.status_code} while requesting {exc.request.url!r}. Page limit exceeded")
        return False

    html = HTMLParser(resp.text)

    return html

def extract_text(html,selector:str,**args):
    try:
        return html.css_first(selector).text()
    except AttributeError:
        if args:
            return extract_text(html,args["args"]) # doesn't work for more than 1 args value
        None

def parse_page(html):
    products = html.css("div[class |= productCard]") #divs with class that contains productCard
    for product in products:
        yield urljoin("https://www.karkkainen.com",product.css_first("a").attributes["href"])
    


def main():
    baseurl = "https://www.karkkainen.com/verkkokauppa/pyoraily?offset="
    for page_number in range(0,2):
        print(f"page {page_number+1} is printed next")
        html = get_html(baseurl, page=page_number*60)
        if html == False:
            break
        product_urls = parse_page(html)
        for url in product_urls:
            print(url)
            productPageHtml = get_html(url)
            time.sleep(2)
            if productPageHtml == False:
                continue
            print(productPageHtml.css_first("h1[data-testid = product-name-desktop]").text())

if __name__ == "__main__":
    main()


# TODO: https://www.youtube.com/watch?v=DHvzCVLv_FA&t=98s
#       https://selectolax.readthedocs.io/en/latest/parser.html#selectolax.parser.HTMLParser.css_matches
#       https://www.w3schools.com/cssref/css_selectors.php