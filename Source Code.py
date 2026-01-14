import mysql.connector
import matplotlib.pyplot as plt
import sys
import time
# --- Header ---
print("="*60)
print("Welcome to CUENTAS: Residential Utility Tracker")
print("Developed by: Keeratsingh Dhillon (XII Non-Medical)")
print("="*60)


# --- Database Configuration ---
# NOTE: We need to replace these placeholder credentials with our actual MySQL database credentials.
DB_CONFIG = {
    'host': 'localhost', #"localhost" is default credential
    'user': 'root', #"root" is defult credential
    'password': '123456', # Change this credential with your own password
    'database': 'society_db' # Ensure this database is created on your MySQL server
}

# Global variables for connection and cursor, definitions of thhis out of syllabus content mentioned in the project properly..
connection = None 
cursor = None 

def establish_connection():
    """Attempts to connect to the MySQL database."""
    global connection, cursor
    print("\n--- Establishing Database Connection ---")
    try:
        # Attempting to establish the connection here
        connection = mysql.connector.connect(**DB_CONFIG)
        # Create a cursor object for executing SQL queries
        cursor = connection.cursor(buffered=True) 
        print("Database connection established successfully.")

        # Check if 'bills' table exists, if not, here it is being created 
        # This handles the initial setup (DDL part)
        create_table_query = """
        CREATE TABLE IF NOT EXISTS bills (
            bill_id INT PRIMARY KEY AUTO_INCREMENT,
            flat_number VARCHAR(10) NOT NULL,
            owner_name VARCHAR(50) NOT NULL,
            bill_month VARCHAR(10) NOT NULL,
            bill_type VARCHAR(20) NOT NULL,
            amount DECIMAL(10, 2) NOT NULL,
            status VARCHAR(10) NOT NULL DEFAULT 'Pending'
        );
        """
        cursor.execute(create_table_query)
        connection.commit()
        print("Required 'bills' table ensured and ready.")

    except mysql.connector.Error as err:
        # This part is going to handle the error in such a way that the real problem is visible to the user
        print(f"\n[ERROR] Failed to connect to MySQL: {err}")
        print("Please check your DB_CONFIG credentials and ensure the MySQL server is running.")
        sys.exit(1) # Terminates the program if connection fails

def display_menu():
    """Displays the main application menu."""
    print("\n" + "="*50)
    print("      Cuentas: Residential Utility Tracker")
    print("="*50)
    print("1. Add New Pending Bill (DML: INSERT)")
    print("2. Mark Bill as Paid (DML: UPDATE)")
    print("3. Calculate Flat Total Dues (Aggregate: SUM & WHERE)")
    print("4. Smart Financial Check (Grouping: GROUP BY & Matplotlib)")
    print("5. View All Defaulters (DQL: SELECT DISTINCT)")
    print("6. Exit Application")
    print("="*50)

def add_new_bill():
    """Feature 1: Adds a new bill record to the database (INSERT)."""
    print("\n--- 1. ADD NEW PENDING BILL ---")
    try:
        # Collecting inputs from the user
        flat_number = input("Enter Flat Number (e.g., A-101): ").strip().upper()
        owner_name = input("Enter Owner Name: ").strip()
        bill_month = input("Enter Bill Month (e.g., Jan-2025): ").strip()
        
        print("Select Bill Type:")
        print("   1: Maintenance")
        print("   2: Electricity")
        print("   3: Water")
        type_choice = input("Enter choice (1/2/3): ").strip()

        if type_choice == '1':
            bill_type = 'Maintenance'
        elif type_choice == '2':
            bill_type = 'Electricity'
        elif type_choice == '3':
            bill_type = 'Water'
        else:
            print("[WARNING] Invalid bill type choice. Aborting.") #any other number than (1/2/3) gives this Warning
            return

        # Ensure amount is a valid number in float database format
        amount = float(input("Enter Amount Due: "))
        
        # SQL INSERT query using parameterized values (%s) for security
        insert_query = ("INSERT INTO bills "
                        "(flat_number, owner_name, bill_month, bill_type, amount) "
                        "VALUES (%s, %s, %s, %s, %s)")
        
        bill_data = (flat_number, owner_name, bill_month, bill_type, amount)
        
        # Execute the query and commit the change
        cursor.execute(insert_query, bill_data)
        connection.commit()
        print(f"\n[SUCCESS!!] Bill added successfully for Flat {flat_number} ({bill_type}). Status: Pending.")

    except ValueError:
        print("[ERROR!!] Invalid input for amount. Please enter a number.")
    except Exception as e:
        print(f"[ERROR!!] An unexpected error occurred: {e}")
        connection.rollback() # Undo changes if the INSERT failed

def mark_bill_as_paid():
    """Feature 2: Updates a bill status from 'Pending' to 'Paid' (UPDATE)."""
    print("\n--- 2. MARK BILL AS PAID ---")
    
    # List pending bills to allow the user to select the bill_id
    print("Fetching pending bills for reference...")
    pending_query = "SELECT bill_id, flat_number, bill_type, amount, bill_month FROM bills WHERE status = 'Pending'"
    cursor.execute(pending_query)
    pending_bills = cursor.fetchall()

    if not pending_bills:
        print("[INFO] No pending bills found to mark as paid.")
        return

    # Display pending bills in a formatted table
    print("\n| ID | Flat No. | Type | Amount | Month |")
    print("|----|----------|----------|--------|-------|")
    for bill in pending_bills:
        # bill[0] is bill_id, bill[3] is amount
        print(f"| {bill[0]:<2} | {bill[1]:<8} | {bill[2]:<8} | {bill[3]:<6.2f} | {bill[4]:<5} |")

    try:
        bill_id = int(input("\nEnter the Bill ID to mark as Paid: "))
        
        # SQL UPDATE query. It ensures only 'Pending' bills are updated.
        update_query = "UPDATE bills SET status = 'Paid' WHERE bill_id = %s AND status = 'Pending'"
        
        cursor.execute(update_query, (bill_id,))
        
        # Check if any row was actually modified
        if cursor.rowcount > 0:
            connection.commit()
            print(f"\n[SUCCESS] Bill ID {bill_id} marked as Paid.")
        else:
            print(f"[WARNING] Bill ID {bill_id} not found or was already marked Paid. No changes made.")

    except ValueError:
        print("[ERROR] Invalid input. Please enter a numeric Bill ID.")
    except Exception as e:
        print(f"[ERROR] An unexpected error occurred: {e}")
        connection.rollback()

def calculate_flat_dues():
    """Feature 3: Calculates total outstanding amount for a flat (SUM & WHERE)."""
    print("\n--- 3. CALCULATE FLAT TOTAL DUES ---")
    flat_number = input("Enter Flat Number to check dues (e.g., A-101): ").strip().upper()
    
    # SQL query using the Aggregate function SUM() and the WHERE clause
    # Checks only records that are 'Pending'
    sum_query = """
    SELECT SUM(amount) 
    FROM bills 
    WHERE flat_number = %s AND status = 'Pending'
    """
    
    cursor.execute(sum_query, (flat_number,))
    result = cursor.fetchone()
    
    # Check if the result is not None (SUM returns NULL if no matching rows are found)
    total_dues = result[0] if result and result[0] is not None else 0.00
    
    print(f"\nTotal Outstanding Dues for Flat {flat_number}: ₹ {total_dues:,.2f}")

def financial_check_and_plot():
    """Feature 4: Groups and sums pending dues by bill type (GROUP BY & Matplotlib)."""
    print("\n--- 4. SMART FINANCIAL CHECK (Pending Dues Analysis) ---")

    # SQL query using GROUP BY and SUM()
    # This aggregates pending amounts for each distinct bill_type
    analysis_query = """
    SELECT bill_type, SUM(amount) 
    FROM bills 
    WHERE status = 'Pending' 
    GROUP BY bill_type
    """
    
    cursor.execute(analysis_query)
    results = cursor.fetchall()
    
    if not results:
        print("[INFO] No pending bills found for analysis.")
        return

    # Prepare data for plotting and console output
    types = [row[0] for row in results]
    amounts = [float(row[1]) for row in results] # Convert Decimal to float for plotting

    print("\nPending Dues by Utility Type:")
    print("| Type | Total Pending Amount |")
    print("|--------------------|------------------------|")
    for t, a in zip(types, amounts):
        print(f"| {t:<18} | ₹ {a:,.2f} |")


    # --- Matplotlib Visualization (Bar Chart) ---
    plt.figure(figsize=(9, 6))
    bars = plt.bar(types, amounts, color=['#4CAF50', '#FF9800', '#2196F3']) # Custom colors
    
    # Adding labels and title
    plt.xlabel("Utility Type (Bill_Type)", fontweight='bold')
    plt.ylabel("Total Outstanding Amount (₹)", fontweight='bold')
    plt.title("Pending Dues Financial Analysis (GROUP BY)", fontweight='bold', fontsize=14)
    plt.xticks(rotation=15) 
    
    # Add the value on top of each bar for clarity
    for bar in bars:
        yval = bar.get_height()
        # Display the amount formatted as currency
        plt.text(bar.get_x() + bar.get_width()/2.0, yval + 50, f'₹{yval:,.0f}', ha='center', va='bottom', fontsize=10)
        
    plt.grid(axis='y', linestyle='--', alpha=0.7)
    plt.tight_layout() # Adjust layout to prevent labels from cutting off
    plt.show() # Display the chart
    print("\n[SUCCESS] Financial Analysis chart displayed successfully.")


def view_all_defaulters():
    """Feature 5: Shows unique flats with pending bills (SELECT DISTINCT)."""
    print("\n--- 5. VIEW ALL DEFAULTERS ---")
    
    # SQL query using SELECT DISTINCT on flat_number and owner_name
    # Ensures each defaulting flat/owner pair appears only once
    defaulters_query = """
    SELECT DISTINCT flat_number, owner_name
    FROM bills 
    WHERE status = 'Pending'
    ORDER BY flat_number
    """
    
    cursor.execute(defaulters_query)
    defaulters = cursor.fetchall()

    if not defaulters:
        print("[INFO] Great news! There are currently no defaulters.")
        return

    print(f"\nTotal Defaulters Found: {len(defaulters)}")
    print("\n| Flat No. | Owner Name |")
    print("|----------|-------------------|")
    for flat, owner in defaulters:
        print(f"| {flat:<8} | {owner:<17} |")

def main_program():
    """Main application loop."""
    # 1. Establish database connection and set up the table
    establish_connection()
    
    while True:
        # 2. Display menu and get user input
        display_menu()
        choice = input("Enter your choice (1-6): ").strip()
        
        # 3. Handle user choice by calling the corresponding function
        if choice == '1':
            add_new_bill()
        elif choice == '2':
            mark_bill_as_paid()
        elif choice == '3':
            calculate_flat_dues()
        elif choice == '4':
            financial_check_and_plot()
        elif choice == '5':
            view_all_defaulters()
        elif choice == '6':
            print("\n[INFO] Closing database connection. Thank you for using Cuentas!")
            break
        else:
            print("[WARNING!!!] Invalid choice. Please enter a number between 1 and 6.")
        
        # Pause briefly to make the console output readable
        time.sleep(2) 

    # 4. Clean up connection upon exiting the loop
    if connection and connection.is_connected():
        cursor.close()
        connection.close()

if __name__ == "__main__":
    # Starts the application
    main_program()
