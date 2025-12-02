### Utility Functions
import pandas as pd
import sqlite3
from sqlite3 import Error

def create_connection(db_file, delete_db=False):
    import os
    if delete_db and os.path.exists(db_file):
        os.remove(db_file)

    conn = None
    try:
        conn = sqlite3.connect(db_file)
        conn.execute("PRAGMA foreign_keys = 1")
    except Error as e:
        print(e)

    return conn


def create_table(conn, create_table_sql, drop_table_name=None):
    
    if drop_table_name: # You can optionally pass drop_table_name to drop the table. 
        try:
            c = conn.cursor()
            c.execute("""DROP TABLE IF EXISTS %s""" % (drop_table_name))
        except Error as e:
            print(e)
    
    try:
        c = conn.cursor()
        c.execute(create_table_sql)
    except Error as e:
        print(e)
        
def execute_sql_statement(sql_statement, conn):
    cur = conn.cursor()
    cur.execute(sql_statement)

    rows = cur.fetchall()

    return rows

def step1_create_region_table(data_filename, normalized_database_filename):
    # Inputs: Name of the data and normalized database filename
    # Output: None
    regions = set()

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            cols = line.strip().split("\t")
            region = cols[4].strip()
            if region:
                regions.add(region)

    sorted_regions = sorted(regions)
    region_values = [(r,) for r in sorted_regions]
    conn = create_connection(normalized_database_filename)

    create_sql = """
        CREATE TABLE Region (
            RegionID INTEGER NOT NULL PRIMARY KEY,
            Region TEXT NOT NULL
        );
    """

    create_table(conn, create_sql, drop_table_name="Region")
    insert_sql = "INSERT INTO Region (Region) VALUES (?);"

    with conn:
        conn.executemany(insert_sql, region_values)

    conn.close()

# WRITE YOUR CODE HERE


def step2_create_region_to_regionid_dictionary(normalized_database_filename):
    
    conn = create_connection(normalized_database_filename)
    sql = "SELECT RegionID, Region FROM Region;"
    rows = execute_sql_statement(sql, conn)
    region_dict = {}

    for region_id, region in rows:
        region_dict[region] = region_id

    conn.close()
    return region_dict
    
# WRITE YOUR CODE HERE


def step3_create_country_table(data_filename, normalized_database_filename):
    # Inputs: Name of the data and normalized database filename
    # Output: None
    
# WRITE YOUR CODE HERE
    country_region_pairs = set()

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()
        for line in f:
            cols = line.strip().split("\t")

            country = cols[3].strip()
            region = cols[4].strip()

            if country and region:
                country_region_pairs.add((country, region))

    sorted_pairs = sorted(country_region_pairs, key=lambda x: x[0])

    region_to_regionid = step2_create_region_to_regionid_dictionary(normalized_database_filename)

    country_values = []
    for country, region in sorted_pairs:
        region_id = region_to_regionid[region]
        country_values.append((country, region_id))

    conn = create_connection(normalized_database_filename)

    create_sql = """
        CREATE TABLE Country (
            CountryID INTEGER NOT NULL PRIMARY KEY,
            Country TEXT NOT NULL,
            RegionID INTEGER NOT NULL,
            FOREIGN KEY (RegionID) REFERENCES Region(RegionID)
        );
    """

    create_table(conn, create_sql, drop_table_name="Country")

    insert_sql = """
        INSERT INTO Country (Country, RegionID)
        VALUES (?, ?);
    """

    with conn:
        conn.executemany(insert_sql, country_values)


def step4_create_country_to_countryid_dictionary(normalized_database_filename):

    conn = create_connection(normalized_database_filename)

    sql = "SELECT CountryID, Country FROM Country;"
    rows = execute_sql_statement(sql, conn)

    country_dict = {}

    for country_id, country in rows:
        country_dict[country] = country_id

    conn.close()
    return country_dict
    
# WRITE YOUR CODE HERE
        
        
def step5_create_customer_table(data_filename, normalized_database_filename):
   
  
    country_to_countryid = step4_create_country_to_countryid_dictionary(normalized_database_filename)
    
    customers = set()

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()

        for line in f:
            cols = line.strip().split("\t")
            name = cols[0].strip()
            address = cols[1].strip()
            city = cols[2].strip()
            country = cols[3].strip()


            if name and address and city and country:
                name_parts = name.split()
                first_name = name_parts[0].strip()
                last_name = " ".join(name_parts[1:]).strip() if len(name_parts) > 1 else ""

                country_id = country_to_countryid[country]
                customers.add((first_name, last_name, address, city, country_id))

    customer_values = sorted(customers, key=lambda x: (x[0], x[1], x[2]))

    conn = create_connection(normalized_database_filename)     
        
    create_sql = """
        CREATE TABLE Customer (
            CustomerID INTEGER PRIMARY KEY,
            FirstName TEXT NOT NULL,
            LastName TEXT NOT NULL,
            Address TEXT NOT NULL,
            City TEXT NOT NULL,
            CountryID INTEGER NOT NULL,
            FOREIGN KEY(CountryID) REFERENCES Country(CountryID)
        );
    """

    create_table(conn, create_sql, drop_table_name="Customer")

    insert_sql = """
        INSERT INTO Customer (FirstName, LastName, Address, City, CountryID)            
        VALUES (?, ?, ?, ?, ?)
    """

    with conn:
        conn.executemany(insert_sql, customer_values)
    
    conn.close()
# WRITE YOUR CODE HERE



def step6_create_customer_to_customerid_dictionary(normalized_database_filename):
    
    conn = create_connection(normalized_database_filename)
    sql = "SELECT CustomerID, FirstName, LastName FROM Customer;"
    rows = execute_sql_statement(sql, conn)

    customer_dict = {f"{first_name} {last_name}": customer_id for customer_id, first_name, last_name in rows}
    
    conn.close()
    return customer_dict
# WRITE YOUR CODE HERE
        
def step7_create_productcategory_table(data_filename, normalized_database_filename):
    
    product_categories = set()

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()

        for line in f:
            cols = line.strip().split("\t")

            product_categories_str = cols[6].strip()
            product_desc_str = cols[7].strip()

            if product_categories_str and product_desc_str:
                categories = product_categories_str.split(";")
                descriptions = product_desc_str.split(";")

                for cat, desc in zip(categories, descriptions):
                    cat = cat.strip()
                    desc = desc.strip()
                    if cat and desc:
                        product_categories.add((cat, desc))

    sorted_categories = sorted(product_categories, key=lambda x: x[0])


    conn = create_connection(normalized_database_filename)


    create_sql = """
        CREATE TABLE ProductCategory (
            ProductCategoryID INTEGER PRIMARY KEY,
            ProductCategory TEXT NOT NULL,
            ProductCategoryDescription TEXT NOT NULL
        );
    """


    create_table(conn, create_sql, drop_table_name="ProductCategory")


    insert_sql = "INSERT INTO ProductCategory (ProductCategory, ProductCategoryDescription) VALUES (?, ?);"

    with conn:
        conn.executemany(insert_sql, sorted_categories)
   
    conn.close()

    # Inputs: Name of the data and normalized database filename
    # Output: None

    
# WRITE YOUR CODE HERE

def step8_create_productcategory_to_productcategoryid_dictionary(normalized_database_filename):

    conn = create_connection(normalized_database_filename)

    sql = "SELECT ProductCategoryID, ProductCategory FROM ProductCategory;"   
    rows = execute_sql_statement(sql, conn)
    productcategory_dict = {category: category_id for category_id, category in rows}

    conn.close()
    return productcategory_dict
    
# WRITE YOUR CODE HERE
        

def step9_create_product_table(data_filename, normalized_database_filename):
    

    productcategory_to_id = step8_create_productcategory_to_productcategoryid_dictionary(normalized_database_filename)
    
    products = set()

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()

        for line in f:
            cols = line.strip().split("\t")

            product_names_str = cols[5].strip()
            product_categories_str = cols[6].strip()
            product_prices_str = cols[8].strip()

            if product_names_str and product_categories_str and product_prices_str:
                product_names = product_names_str.split(";")
                product_categories = product_categories_str.split(";")
                product_prices = product_prices_str.split(";")

                for name, category, price in zip(product_names, product_categories, product_prices):
                    name = name.strip()
                    category = category.strip()
                    try:
                        price = float(price.strip())
                    except ValueError:
                        continue

                    if name and category:
                        category_id = productcategory_to_id.get(category)
                        if category_id:
                            products.add((name, price, category_id))



    sorted_products = sorted(products, key=lambda x: x[0])


    conn = create_connection(normalized_database_filename)


    create_sql = """
        CREATE TABLE Product (
            ProductID INTEGER PRIMARY KEY,
            ProductName TEXT NOT NULL,
            ProductUnitPrice REAL NOT NULL,
            ProductCategoryID INTEGER NOT NULL,
            FOREIGN KEY(ProductCategoryID) REFERENCES ProductCategory(ProductCategoryID)
        );
    """


    create_table(conn, create_sql, drop_table_name="Product")


    insert_sql = """
        INSERT INTO Product (ProductName, ProductUnitPrice, ProductCategoryID)
        VALUES(?,?,?);
    """

    with conn:
        conn.executemany(insert_sql, sorted_products)
   
    conn.close()

    # Inputs: Name of the data and normalized database filename
    # Output: None

    
# WRITE YOUR CODE HERE


def step10_create_product_to_productid_dictionary(normalized_database_filename):

    conn = create_connection(normalized_database_filename)  

    sql = "SELECT ProductID, ProductName FROM Product;"
    rows = execute_sql_statement(sql, conn)

    product_dict = {}

    for product_id, product_name in rows:
        product_dict[product_name] = product_id

    conn.close()
    return product_dict
# WRITE YOUR CODE HERE
        

def step11_create_orderdetail_table(data_filename, normalized_database_filename):
    
    customer_to_id = step6_create_customer_to_customerid_dictionary(normalized_database_filename)
    product_to_id = step10_create_product_to_productid_dictionary(normalized_database_filename)

    import datetime

    order_details = []

    with open(data_filename, "r", encoding="utf-8") as f:
        header = f.readline()

        for line in f:
            cols = line.strip().split("\t")
            name = cols[0].strip()
            product_names_str = cols[5].strip()
            product_categories_str = cols[6].strip()
            product_desc_str = cols[7].strip()
            product_prices_str = cols[8].strip()
            quantities_str = cols[9].strip()
            dates_str = cols[10].strip()

            if not name or not product_names_str:
                continue

            name_parts = name.split()
            first_name = name_parts[0]
            last_name = " ".join(name_parts[1:]) if len(name_parts) > 1 else ""
            full_name = f"{first_name} {last_name}"

            if full_name not in customer_to_id:
                continue

            customer_id = customer_to_id[full_name]

            product_names = product_names_str.split(";")
            quantities = quantities_str.split(";")
            dates = dates_str.split(";")

            for pname, qty, dt in zip(product_names, quantities, dates):
                pname = pname.strip()
                qty = qty.strip()
                dt = dt.strip()

                if not pname or not qty or not dt:
                    continue

                if pname not in product_to_id:
                    continue

                product_id = product_to_id[pname]

                try:
                    qty_int = int(qty)
                except:
                    continue

                try:
                    order_date = datetime.datetime.strptime(dt, "%Y%m%d").strftime("%Y-%m-%d")
                except:
                    continue

                order_details.append((customer_id, product_id, order_date, qty_int))


    conn = create_connection(normalized_database_filename)

    create_sql = """
        CREATE TABLE OrderDetail (
            OrderID INTEGER NOT NULL PRIMARY KEY,
            CustomerID INTEGER NOT NULL,
            ProductID INTEGER NOT NULL,
            OrderDate TEXT NOT NULL,
            QuantityOrdered INTEGER NOT NULL,
            FOREIGN KEY(CustomerID) REFERENCES Customer(CustomerID),
            FOREIGN KEY(ProductID) REFERENCES Product(ProductID)
        );
    """

    create_table(conn, create_sql, drop_table_name="OrderDetail")

    insert_sql = """
        INSERT INTO OrderDetail (CustomerID, ProductID, OrderDate, QuantityOrdered)
        VALUES (?,?,?,?);
    """

    with conn:
        conn.executemany(insert_sql, order_details)


    conn.close()


    # Inputs: Name of the data and normalized database filename
    # Output: None

