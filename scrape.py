import os
import time
import mysql.connector
from getpass import getpass
import requests
from bs4 import BeautifulSoup

RATINGS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}

import logging
logging.basicConfig(filename="scraper.log")

def fetch(url):
    for attempt in range(1, 4):
        try:
            r = requests.get(url, timeout=10)
            r.raise_for_status()
            return r.content
        except requests.RequestException as e:
            logging.warning("Attempt %s failed: %s", attempt, e)
            time.sleep(2)
    return ""
start = time.time()
books = []

for page in range(1, 51):
    url = f"https://books.toscrape.com/catalogue/page-{page}.html"
    soup = BeautifulSoup(fetch(url), "html.parser")
    for b in soup.select("article.product_pod"):
        price = float(b.select_one(".price_color").text.lstrip("£"))
        rating = RATINGS[b.select_one(".star-rating")["class"][1]]
        stock = b.select_one(".availability").text.strip()
        books.append((b.h3.a["href"], b.h3.a["title"], price, rating, stock))
    time.sleep(1)

print(len(books))



db = mysql.connector.connect(host="localhost", user="root",
                             password=os.environ["MYSQL_PASSWORD"], database="bookdb")
cur = db.cursor()
cur.execute("""CREATE TABLE IF NOT EXISTS books (url VARCHAR(255) PRIMARY KEY,
    title VARCHAR(500), price DECIMAL(6,2), rating INT, stock VARCHAR(50))""")
cur.executemany("REPLACE INTO books VALUES (%s,%s,%s,%s,%s)", books)
db.commit()
db.close()
print("Saved to database")

import pandas as pd

df = pd.DataFrame(books, columns=["url", "title", "price", "rating", "stock"])
summary = df.groupby("rating").agg(books=("title", "count"),
                                   average_price=("price", "mean")).round(2)

with pd.ExcelWriter("report.xlsx") as writer:
    summary.to_excel(writer, sheet_name="Summary")
    df.to_excel(writer, sheet_name="Books", index=False)
print("Report created")
print("Seconds:", round(time.time() - start))