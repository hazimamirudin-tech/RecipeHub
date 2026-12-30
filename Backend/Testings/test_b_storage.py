import os
from pathlib import Path
from getpass import getpass
from dotenv import load_dotenv
from supabase import create_client

# Load Supabase credentials
load_dotenv(Path(__file__).with_name(".env"))

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# User B login credentials
email = input("Enter User B email: ")
password = getpass("Enter User B password: ")

# Sign in as User B
response = supabase.auth.sign_in_with_password({
    "email": email,
    "password": password
})

user_b_id = response.user.id

print("Successfully logged in as User B!")
print("Authenticated User ID:", user_b_id)

# User A's image location
user_a_id = "f113d9e5-7372-4482-9766-1633e6490ce3"
storage_path = f"{user_a_id}/Chicken_Pasta.jpg"

print("Attempting to access User A's image...")

# Attempt to download User A's image
try:
    result = supabase.storage.from_("recipe-images").download(
        storage_path
    )

    print("User B can access User A's image!")

except Exception as e:
    print("Access denied! User B cannot access User A's image")
    print("Error:", e)