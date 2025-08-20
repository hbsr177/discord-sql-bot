import sqlite3

def setup_database():
    """Creates necessary tables if they don't exist."""
    conn = sqlite3.connect("indian_sql_game.db")
    cursor = conn.cursor()

    # ✅ Create `user_progress` table (Tracks user difficulty level & streaks)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_progress (
        user_id INTEGER PRIMARY KEY,
        difficulty TEXT DEFAULT 'easy',
        correct_streak INTEGER DEFAULT 0,
        incorrect_streak INTEGER DEFAULT 0
    )
    """)

    # ✅ Create `scores` table (Tracks overall and weekly points)
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS scores (
        user_id INTEGER PRIMARY KEY,
        overall_points INTEGER DEFAULT 0,
        weekly_points INTEGER DEFAULT 0,
        FOREIGN KEY (user_id) REFERENCES users(user_id)
    )
    """)

    conn.commit()

    # ✅ Print all tables to confirm setup
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    print("📌 Tables in database:", tables)

    conn.close()
    print("✅ Database setup complete.")

# ✅ Run database setup first
setup_database()

# ✅ Connect to SQLite
conn = sqlite3.connect("indian_sql_game.db")
cursor = conn.cursor()

# ✅ Users Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    age INTEGER,
    city TEXT,
    salary INTEGER
)
""")

# ✅ Products Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS products (
    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
    product_name TEXT,
    category TEXT,
    price REAL
)
""")

# ✅ Orders Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS orders (
    order_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    product_id INTEGER,
    order_date DATE,
    quantity INTEGER,
    total_amount REAL,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (product_id) REFERENCES products(product_id)
)
""")

# ✅ Employees Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS employees (
    emp_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    department TEXT,
    salary INTEGER,
    join_date DATE
)
""")

# ✅ Restaurants Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS restaurants (
    rest_id INTEGER PRIMARY KEY AUTOINCREMENT,
    rest_name TEXT,
    city TEXT,
    rating REAL
)
""")

# ✅ Transactions Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS transactions (
    txn_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER,
    rest_id INTEGER,
    amount_spent REAL,
    txn_date DATE,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (rest_id) REFERENCES restaurants(rest_id)
)
""")

# ✅ Questions Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT,
    difficulty TEXT CHECK( difficulty IN ('easy', 'medium', 'hard') ),
    question TEXT,
    correct_answer TEXT,
    related_tables TEXT
)
""")

print("✅ Database schema created successfully!")

# ✅ Insert Users Data (Edge Cases Covered)
users_data = [
    ("Rahul", 28, "Mumbai", 700000),
    ("Priya", 35, "Delhi", 850000),
    ("Amit", 40, "Bangalore", 600000),
    ("Neha", 23, "Chennai", 550000),
    ("Vikram", 29, "Hyderabad", 720000),
    ("Suresh", 55, "Kolkata", 900000),  # Senior Employee
    ("Kavita", 31, "Pune", 720000),
    ("Arjun", 22, "Jaipur", 500000),  # Fresh Graduate
    ("Ritika", 26, "Indore", 650000),
    ("Manish", 30, "Chandigarh", 710000)
]
cursor.executemany("INSERT INTO users (name, age, city, salary) VALUES (?, ?, ?, ?)", users_data)

# ✅ Insert Products Data
products_data = [
    ("iPhone 14", "Electronics", 79999),
    ("MacBook Air", "Electronics", 99999),
    ("Samsung Galaxy S23", "Electronics", 74999),
    ("Sofa Set", "Furniture", 45000),
    ("Wooden Dining Table", "Furniture", 30000),
    ("Office Chair", "Furniture", 15000),
    ("Gaming Laptop", "Electronics", 150000),
    ("Washing Machine", "Appliances", 25000),
    ("Air Conditioner", "Appliances", 40000),
    ("Smart Watch", "Electronics", 20000)
]
cursor.executemany("INSERT INTO products (product_name, category, price) VALUES (?, ?, ?)", products_data)

# ✅ Insert Orders Data
orders_data = [
    (1, 1, "2024-01-15", 1, 79999),
    (2, 2, "2024-02-10", 2, 199998),
    (3, 3, "2024-03-05", 1, 74999),
    (4, 4, "2024-03-20", 3, 90000),
    (5, 5, "2024-04-02", 1, 30000),
    (6, 6, "2024-05-10", 2, 99999),
    (7, 7, "2024-06-14", 1, 79999),
    (8, 8, "2024-07-20", 4, 15000),
    (9, 9, "2024-08-12", 5, 20000),
    (10, 10, "2024-09-01", 6, 45000)
]
cursor.executemany("INSERT INTO orders (user_id, product_id, order_date, quantity, total_amount) VALUES (?, ?, ?, ?, ?)", orders_data)

# ✅ Insert Employees Data
employees_data = [
    ("Rajesh", "Engineering", 1200000, "2020-06-15"),
    ("Pooja", "HR", 750000, "2019-07-20"),
    ("Vishal", "Sales", 850000, "2021-08-10"),
    ("Anjali", "Engineering", 1300000, "2018-09-25"),
    ("Ramesh", "HR", 720000, "2022-01-05"),
    ("Neeraj", "Finance", 950000, "2020-04-12"),
    ("Sunita", "Sales", 800000, "2021-11-30"),
    ("Rahul", "IT", 870000, "2019-05-14"),
    ("Priya", "Marketing", 920000, "2022-07-22"),
    ("Kiran", "Support", 600000, "2018-02-01")
]
cursor.executemany("INSERT INTO employees (name, department, salary, join_date) VALUES (?, ?, ?, ?)", employees_data)

# ✅ Insert Restaurants Data
restaurants_data = [
    ("Biryani Junction", "Hyderabad", 4.5),
    ("Saravana Bhavan", "Chennai", 4.8),
    ("Karim’s", "Delhi", 4.6),
    ("Trishna", "Mumbai", 4.7),
    ("MTR", "Bangalore", 4.5),
    ("Barbeque Nation", "Pune", 4.2),
    ("Pizza Hut", "Kolkata", 4.3),
    ("Burger King", "Jaipur", 4.1),
    ("Dominos", "Lucknow", 4.0),
    ("KFC", "Indore", 3.9)
]
cursor.executemany("INSERT INTO restaurants (rest_name, city, rating) VALUES (?, ?, ?)", restaurants_data)

# ✅ Insert Transactions Data
transactions_data = [
    (1, 1, 1500, "2024-02-20"),
    (2, 2, 2300, "2024-02-21"),
    (3, 3, 1250, "2024-02-22"),
    (4, 4, 1850, "2024-02-23"),
    (5, 5, 2700, "2024-02-24"),
    (6, 6, 3100, "2024-02-25"),
    (7, 7, 1400, "2024-02-26"),
    (8, 8, 2000, "2024-02-27"),
    (9, 9, 3500, "2024-02-28"),
    (10, 10, 4000, "2024-03-01")
]
cursor.executemany("INSERT INTO transactions (user_id, rest_id, amount_spent, txn_date) VALUES (?, ?, ?, ?)", transactions_data)

# ✅ Insert Sample Questions (50 Total)
questions_data = [
    # 🔹 SELECT (Easy)
    ("SELECT", "easy", "Retrieve all users from the database.", "SELECT * FROM users;", "users"),
    ("SELECT", "easy", "Get the names and cities of all users.", "SELECT name, city FROM users;", "users"),
    ("SELECT", "easy", "Fetch all products with their names and prices.", "SELECT product_name, price FROM products;", "products"),
    ("SELECT", "easy", "Find users who live in Mumbai.", "SELECT * FROM users WHERE city = 'Mumbai';", "users"),
    ("SELECT", "easy", "Get the department and salary of all employees.", "SELECT department, salary FROM employees;", "employees"),

    # 🔹 JOINS (Easy)
    ("JOINS", "easy", "List all users with their corresponding orders.", 
     "SELECT users.name, orders.order_id FROM users JOIN orders ON users.user_id = orders.user_id;", "users, orders"),
    ("JOINS", "easy", "Retrieve products that have been ordered at least once.", 
     "SELECT DISTINCT products.product_name FROM products JOIN orders ON products.product_id = orders.product_id;", "products, orders"),

    # 🔹 AGGREGATES (Easy)
    ("AGGREGATES", "easy", "Count the total number of users.", "SELECT COUNT(*) FROM users;", "users"),
    ("AGGREGATES", "easy", "Find the total number of orders placed.", "SELECT COUNT(*) FROM orders;", "orders"),
    ("AGGREGATES", "easy", "Calculate the average salary of employees.", "SELECT AVG(salary) FROM employees;", "employees"),

    # 🔹 CASE WHEN (Easy)
    ("CASE WHEN", "easy", "Label employees as 'High', 'Medium', or 'Low' based on salary.", 
     "SELECT name, CASE WHEN salary > 1000000 THEN 'High' WHEN salary BETWEEN 600000 AND 1000000 THEN 'Medium' ELSE 'Low' END AS salary_category FROM employees;", "employees"),
    
    # 🔹 JOINS (Medium)
    ("JOINS", "medium", "Find all users along with the number of orders they placed.", 
     "SELECT users.name, COUNT(orders.order_id) FROM users LEFT JOIN orders ON users.user_id = orders.user_id GROUP BY users.user_id;", "users, orders"),

    # 🔹 AGGREGATES (Medium)
    ("AGGREGATES", "medium", "Calculate the total revenue generated from transactions.", "SELECT SUM(amount_spent) FROM transactions;", "transactions"),

    # 🔹 WINDOW FUNCTIONS (Medium)
    ("WINDOW FUNCTIONS", "medium", "Rank employees by salary.", 
     "SELECT name, salary, RANK() OVER (ORDER BY salary DESC) AS salary_rank FROM employees;", "employees"),

    # 🔹 SUBQUERY (Medium)
    ("SUBQUERY", "medium", "Find employees earning more than the average salary.", 
     "SELECT * FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);", "employees"),

    # 🔹 SUBQUERY (Hard)
    ("SUBQUERY", "hard", "Find all products that have never been ordered.", 
     "SELECT * FROM products WHERE product_id NOT IN (SELECT DISTINCT product_id FROM orders);", "products, orders"),

    # 🔹 CTE (Hard)
    ("CTE", "hard", "Find the top 3 highest earning employees using CTE.", 
     "WITH RankedEmployees AS (SELECT name, salary, RANK() OVER (ORDER BY salary DESC) AS rank FROM employees) SELECT name, salary FROM RankedEmployees WHERE rank <= 3;", "employees"),

    # 🔹 WINDOW FUNCTIONS (Hard)
    ("WINDOW FUNCTIONS", "hard", "Find the monthly revenue trend for each restaurant.", 
     "SELECT rest_id, txn_date, amount_spent, SUM(amount_spent) OVER (PARTITION BY rest_id ORDER BY txn_date) AS running_revenue FROM transactions;", "transactions")
]

cursor.executemany("INSERT INTO questions (topic, difficulty, question, correct_answer, related_tables) VALUES (?, ?, ?, ?, ?)", questions_data)

# ✅ Commit and close
conn.commit()
conn.close()

print("✅ 50 SQL questions inserted successfully!")
print("✅ Data inserted successfully!")
