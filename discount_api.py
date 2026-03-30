from flask import Flask, request, redirect
from flask_sqlalchemy import SQLAlchemy
import re
import lidl_scraper
import time

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///discount_api_database.db'
app.app_context().push()
db = SQLAlchemy(app)

class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(80), nullable=True)
    price = db.Column(db.Float, nullable=True)
    shop = db.Column(db.String(80), nullable=True)
    oldPrice = db.Column(db.Float, nullable=True)
    basePriceText = db.Column(db.String(80), nullable=True)
    percentageDiscount = db.Column(db.Integer, nullable=True)
    stockAvailability = db.Column(db.String(80), nullable=True)

@app.route('/')
def index():
    return 'Hello!'

@app.route('/products',strict_slashes=False) 
def get_products():# GETs all products
    products = Product.query.all()
    output = []
    for product in products:
        product_data = {
            'title': product.title,
            'price': product.price,
            'shop': product.shop,
            'oldPrice': product.oldPrice,
            'basePriceText': product.basePriceText,
            'percentageDiscount': product.percentageDiscount,
            'stockAvailability': product.stockAvailability
            }
        output.append(product_data)
    return {"products":output}

@app.route('/products/<title>',strict_slashes=False) 
def get_products_by_title(title):# GETs title-filtered products
    products = Product.query.filter(Product.title.ilike(f"%{title}%")).all()
    output = []
    for product in products:
        product_data = {
            'title': product.title,
            'price': product.price,
            'shop': product.shop,
            'oldPrice': product.oldPrice,
            'basePriceText': product.basePriceText,
            'percentageDiscount': product.percentageDiscount,
            'stockAvailability': product.stockAvailability
            }
        output.append(product_data)
    return {"products":output}

@app.route('/products/refresh', strict_slashes=False)
def scrape_products():
    try:
        # Step 1: Scrape
        product_data = lidl_scraper.scrape()

        # Step 2: Clear old products
        num_deleted = Product.query.filter(Product.shop == "Lidl").delete()
        db.session.commit()  # commit deletion
        print(f"Deleted {num_deleted} old products")

        # Step 3: Add new products
        for product in product_data:
            db_product = Product(
                title=product["title"],
                price=product["price"],
                shop=product["shop"],
                oldPrice=product["oldPrice"],
                basePriceText=product["basePriceText"],
                percentageDiscount=product["percentageDiscount"],
                stockAvailability=product["stockAvailability"]
            )
            db.session.add(db_product)
            print(f"Added {db_product} to db.session")
        
        db.session.commit()  # commit all inserts
        print("Added all products successfully")

        # Step 4: Redirect or return status
        return redirect("/products", code=301)

    except Exception as e:
        db.session.rollback()  # rollback if any error
        return {"error": str(e)}, 500

if __name__ == "__main__":
    app.run(debug=True)


# https://chatgpt.com/c/68bc1737-ccb8-832c-ae01-fa76e4fb1cae
# https://www.lidl.fi/c/ruoka-ja-juoma/s10068374
# postman

# further TODO's:
# add another scraper to either k-citymarket or s-market/prisma
# 2. instead of /products/refresh , app would keep track of last
# refresh time for each endpoint 
# and refresh/scrape when endpoint is called if enough time has passed