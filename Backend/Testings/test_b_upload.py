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

# Attempt to upload into User A's folder
user_a_id = "e1f8f113-70fe-471f-8fc8-10f8ffa2bfbf"

file_path = "/Users/akmalhazim/Desktop/Chicken_Pasta.jpg"
storage_path = f"{user_a_id}/Unauthorized_Test.jpg"

print("User B UUID:", user_b_id)
print("Target User A UUID:", user_a_id)
print("Upload destination:", storage_path)
print("Attempting to upload into User A's folder...")

try:
    with open(file_path, "rb") as image:
        result = supabase.storage.from_("recipe-images").upload(
            path=storage_path,
            file=image,
            file_options={
                "content-type": "image/jpeg",
                "upsert": "false"
            }
        )

    print("User B uploaded into User A's folder!")

except Exception as e:
    print("Access denied! User B cannot upload in User A's folder.")
    print("Error", e)