import pandas as pd
import sqlite3

# Connect to (or create) a SQLite database file
# If finance.db doesn't exist yet, this command creates it
conn = sqlite3.connect("finance.db")
print("Database connection opened.")

# Load your supermarket CSV
df_supermarkets = pd.read_csv("uk_supermarkets.csv")
print(f"Loaded {len(df_supermarkets)} supermarket rows from CSV")

# Write the DataFrame into a SQL table called 'supermarkets'
df_supermarkets.to_sql("supermarkets", conn, if_exists="replace", index=False)
print("Wrote 'supermarkets' table to the database")

# Also load your SME data into the same database, as a separate table
df_smes = pd.read_csv("uk_smes.csv")
print(f"Loaded {len(df_smes)} SME rows from CSV")
df_smes.to_sql("smes", conn, if_exists="replace", index=False)
print("Wrote 'smes' table to the database")

# Confirm what tables now exist
cursor = conn.cursor()
cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = cursor.fetchall()
print(f"\nTables in the database: {tables}")

# Close the connection cleanly
conn.close()
print("\nDone. Database file 'finance.db' is ready.")