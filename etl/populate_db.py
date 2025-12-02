import sys
import os

# FORCE Python to treat the project root as an importable module path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
sys.path.insert(0, PROJECT_ROOT)

from app.utils import get_db_url
import psycopg2
from psycopg2 import extras
from datetime import datetime


DATA_FILE = os.path.join(PROJECT_ROOT, "data", "data.csv")


DDL_SQL = """
DROP TABLE IF EXISTS OrderDetail CASCADE;
DROP TABLE IF EXISTS Product CASCADE;
DROP TABLE IF EXISTS ProductCategory CASCADE;
DROP TABLE IF EXISTS Customer CASCADE;
DROP TABLE IF EXISTS Country CASCADE;
DROP TABLE IF EXISTS Region CASCADE;

CREATE TABLE Region (
    RegionID   SERIAL PRIMARY KEY,
    Region     TEXT NOT NULL UNIQUE
);

CREATE TABLE Country (
    CountryID  SERIAL PRIMARY KEY,
    Country    TEXT NOT NULL,
    RegionID   INTEGER NOT NULL,
    FOREIGN KEY (RegionID) REFERENCES Region(RegionID)
);

CREATE TABLE Customer (
    CustomerID INTEGER PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
    FirstName  TEXT NOT NULL,
    LastName   TEXT NOT NULL,
    Address    TEXT NOT NULL,
    City       TEXT NOT NULL,
    CountryID  INTEGER NOT NULL,
    FOREIGN KEY (CountryID) REFERENCES Country(CountryID)
);

CREATE TABLE ProductCategory (
    ProductCategoryID          SERIAL PRIMARY KEY,
    ProductCategory            TEXT NOT NULL,
    ProductCategoryDescription TEXT NOT NULL
);

CREATE TABLE Product (
    ProductID         SERIAL PRIMARY KEY,
    ProductName       TEXT NOT NULL,
    ProductUnitPrice  REAL NOT NULL,
    ProductCategoryID INTEGER NOT NULL,
    FOREIGN KEY (ProductCategoryID) REFERENCES ProductCategory(ProductCategoryID)
);

CREATE TABLE OrderDetail (
    OrderID         SERIAL PRIMARY KEY,
    CustomerID      INTEGER NOT NULL,
    ProductID       INTEGER NOT NULL,
    OrderDate       DATE NOT NULL,
    QuantityOrdered INTEGER NOT NULL,
    FOREIGN KEY (CustomerID) REFERENCES Customer(CustomerID),
    FOREIGN KEY (ProductID)  REFERENCES Product(ProductID)
);
"""


def parse_source_file(filename):
    """
    Parse data.csv once and collect:
      - regions
      - (country, region)
      - customers
      - product categories
      - products
      - raw order details (by names, to map later)
    """
    regions = set()
    country_region_pairs = set()
    customers = set()  # (first, last, address, city, country)
    product_categories = set()  # (category, desc)
    products = set()  # (name, price, category)
    order_details_raw = []  # (full_name, product_name, order_date, quantity)

    with open(filename, "r", encoding="utf-8") as f:
        header = f.readline()  # "Name\tAddress\tCity\tCountry\tRegion\tProductName\t..."
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 11:
                continue

            (name,
             address,
             city,
             country,
             region,
             product_names_str,
             product_categories_str,
             product_desc_str,
             prices_str,
             quantities_str,
             dates_str) = cols

            # Regions & countries
            if region:
                regions.add(region)
            if country and region:
                country_region_pairs.add((country, region))

            # Customers
            if name and address and city and country:
                parts = name.split()
                first_name = parts[0].strip()
                last_name = " ".join(parts[1:]).strip() if len(parts) > 1 else ""
                customers.add((first_name, last_name, address.strip(), city.strip(), country.strip()))

            # Product categories
            if product_categories_str and product_desc_str:
                cats = [c.strip() for c in product_categories_str.split(";")]
                descs = [d.strip() for d in product_desc_str.split(";")]
                for cat, desc in zip(cats, descs):
                    if cat and desc:
                        product_categories.add((cat, desc))

            # Products
            if product_names_str and product_categories_str and prices_str:
                names = [n.strip() for n in product_names_str.split(";")]
                cats = [c.strip() for c in product_categories_str.split(";")]
                prices = [p.strip() for p in prices_str.split(";")]
                for n, c, p in zip(names, cats, prices):
                    if not (n and c and p):
                        continue
                    try:
                        price_val = float(p)
                    except ValueError:
                        continue
                    products.add((n, price_val, c))

            # OrderDetails (uses customer and product names; IDs resolved later)
            if not name or not product_names_str:
                continue
            name_parts = name.split()
            first_name = name_parts[0].strip()
            last_name = " ".join(name_parts[1:]).strip() if len(name_parts) > 1 else ""
            full_name = f"{first_name} {last_name}".strip()

            prod_names = [p.strip() for p in product_names_str.split(";")]
            quantities = [q.strip() for q in quantities_str.split(";")] if quantities_str else []
            dates = [d.strip() for d in dates_str.split(";")] if dates_str else []

            for pname, qty, dt in zip(prod_names, quantities, dates):
                if not (pname and qty and dt):
                    continue
                try:
                    qty_int = int(qty)
                except ValueError:
                    continue
                try:
                    order_date = datetime.strptime(dt, "%Y%m%d").date()
                except ValueError:
                    continue
                order_details_raw.append((full_name, pname, order_date, qty_int))

    return {
        "regions": regions,
        "country_region_pairs": country_region_pairs,
        "customers": customers,
        "product_categories": product_categories,
        "products": products,
        "order_details_raw": order_details_raw,
    }


def main():
    db_url = get_db_url()
    conn = psycopg2.connect(db_url)
    cur = conn.cursor()

    print("Dropping & creating tables...")
    cur.execute(DDL_SQL)
    conn.commit()

    print(f"Parsing source file: {DATA_FILE}")
    data = parse_source_file(DATA_FILE)

    # 1. Region
    print("Inserting Regions...")
    extras.execute_values(
        cur,
        "INSERT INTO Region (Region) VALUES %s",
        [(r,) for r in sorted(data["regions"])],
        template=None
    )
    conn.commit()

    cur.execute("SELECT RegionID, Region FROM Region")
    region_map = {region: region_id for region_id, region in cur.fetchall()}

    # 2. Country
    print("Inserting Countries...")
    country_rows = []
    for country, region in sorted(data["country_region_pairs"], key=lambda x: x[0]):
        region_id = region_map[region]
        country_rows.append((country, region_id))
    extras.execute_values(
        cur,
        "INSERT INTO Country (Country, RegionID) VALUES %s",
        country_rows
    )
    conn.commit()

    cur.execute("SELECT CountryID, Country FROM Country")
    country_map = {country: cid for cid, country in cur.fetchall()}

    # 3. ProductCategory
    print("Inserting ProductCategories...")
    pc_rows = sorted(data["product_categories"], key=lambda x: x[0])
    extras.execute_values(
        cur,
        "INSERT INTO ProductCategory (ProductCategory, ProductCategoryDescription) VALUES %s",
        pc_rows
    )
    conn.commit()

    cur.execute("SELECT ProductCategoryID, ProductCategory FROM ProductCategory")
    pc_map = {cat: pcid for pcid, cat in cur.fetchall()}

    # 4. Customer
    print("Inserting Customers...")
    customer_rows = []
    for first_name, last_name, address, city, country in sorted(data["customers"], key=lambda x: (x[0], x[1], x[2])):
        country_id = country_map[country]
        customer_rows.append((first_name, last_name, address, city, country_id))
    extras.execute_values(
        cur,
        """
        INSERT INTO Customer (FirstName, LastName, Address, City, CountryID)
        VALUES %s
        """,
        customer_rows
    )
    conn.commit()

    cur.execute("SELECT CustomerID, FirstName, LastName FROM Customer")
    customer_map = {
        f"{first} {last}".strip(): cid
        for cid, first, last in cur.fetchall()
    }

    # 5. Product
    print("Inserting Products...")
    product_rows = []
    for name, price, cat in sorted(data["products"], key=lambda x: x[0]):
        pcid = pc_map.get(cat)
        if pcid is None:
            continue
        product_rows.append((name, price, pcid))
    extras.execute_values(
        cur,
        """
        INSERT INTO Product (ProductName, ProductUnitPrice, ProductCategoryID)
        VALUES %s
        """,
        product_rows
    )
    conn.commit()

    cur.execute("SELECT ProductID, ProductName FROM Product")
    product_map = {name: pid for pid, name in cur.fetchall()}

    # 6. OrderDetail
    print("Inserting OrderDetails...")
    od_rows = []
    for full_name, pname, order_date, qty in data["order_details_raw"]:
        cust_id = customer_map.get(full_name)
        prod_id = product_map.get(pname)
        if cust_id is None or prod_id is None:
            continue
        od_rows.append((cust_id, prod_id, order_date, qty))

    extras.execute_values(
        cur,
        """
        INSERT INTO OrderDetail (CustomerID, ProductID, OrderDate, QuantityOrdered)
        VALUES %s
        """,
        od_rows
    )
    conn.commit()

    cur.close()
    conn.close()
    print("✅ Database population complete!")


if __name__ == "__main__":
    main()
