"""
Book Price Tracker
-------------------
Scrapes book listings (title, price, star rating, stock status) from
books.toscrape.com, a public sandbox site built for scraping practice.

Outputs:
    - books_data.csv      : raw scraped data
    - books_data.xlsx      : same data as an Excel file
    - price_by_rating.png : chart of average price per star rating

Usage:
    python scraper.py --pages 5
"""

import argparse
import re
import time
from dataclasses import dataclass, asdict

import matplotlib.pyplot as plt
import pandas as pd
import requests
from bs4 import BeautifulSoup

BASE_URL = "https://books.toscrape.com/catalogue/page-{}.html"
HEADERS = {"User-Agent": "Mozilla/5.0 (portfolio-project scraper; contact: your-email@example.com)"}

RATING_WORDS = {"One": 1, "Two": 2, "Three": 3, "Four": 4, "Five": 5}


@dataclass
class Book:
    title: str
    price: float
    rating: int
    in_stock: bool


def fetch_page(page_number: int) -> BeautifulSoup:
    """Download and parse a single catalogue page."""
    url = BASE_URL.format(page_number)
    response = requests.get(url, headers=HEADERS, timeout=10)
    response.raise_for_status()
    return BeautifulSoup(response.text, "html.parser")


def parse_books(soup: BeautifulSoup) -> list[Book]:
    """Extract book records from a parsed catalogue page."""
    books = []
    for article in soup.select("article.product_pod"):
        title = article.h3.a["title"]

        price_text = article.select_one("p.price_color").text
        price = float(re.sub(r"[^\d.]", "", price_text))

        rating_class = article.select_one("p.star-rating")["class"]
        rating_word = [c for c in rating_class if c != "star-rating"][0]
        rating = RATING_WORDS.get(rating_word, 0)

        in_stock = "In stock" in article.select_one("p.instock.availability").text

        books.append(Book(title=title, price=price, rating=rating, in_stock=in_stock))
    return books


def scrape(pages: int, delay: float = 1.0) -> pd.DataFrame:
    """Scrape the given number of catalogue pages and return a DataFrame."""
    all_books: list[Book] = []
    for page in range(1, pages + 1):
        print(f"Scraping page {page}/{pages}...")
        soup = fetch_page(page)
        all_books.extend(parse_books(soup))
        time.sleep(delay)  # polite delay between requests

    df = pd.DataFrame([asdict(b) for b in all_books])
    return df


def save_outputs(df: pd.DataFrame) -> None:
    df.to_csv("books_data.csv", index=False)
    df.to_excel("books_data.xlsx", index=False)
    print(f"Saved {len(df)} records to books_data.csv and books_data.xlsx")


def plot_price_by_rating(df: pd.DataFrame) -> None:
    avg_price = df.groupby("rating")["price"].mean().sort_index()

    plt.figure(figsize=(7, 4.5))
    bars = plt.bar(avg_price.index.astype(str), avg_price.values, color="#3b82f6")
    plt.xlabel("Star rating")
    plt.ylabel("Average price (£)")
    plt.title("Average book price by star rating")
    plt.bar_label(bars, fmt="£%.2f")
    plt.tight_layout()
    plt.savefig("price_by_rating.png", dpi=150)
    print("Saved chart to price_by_rating.png")


def main():
    parser = argparse.ArgumentParser(description="Scrape book prices and ratings.")
    parser.add_argument("--pages", type=int, default=5, help="Number of catalogue pages to scrape")
    args = parser.parse_args()

    df = scrape(args.pages)
    save_outputs(df)
    plot_price_by_rating(df)


if __name__ == "__main__":
    main()