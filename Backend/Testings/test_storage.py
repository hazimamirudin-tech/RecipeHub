from supabase import create_client
from getpass import getpass

# 1. Supabase credentials
import os
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# 2. User A Credentials
email = input("Enter User A email: ")
password = getpass("Enter User A password: ")
user_id = input("Enter User A UUID: ")

# 3. Connect to Supabase
supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

# 4. Authenticate as User A
response = supabase.auth.sign_in_with_password({
    "email": email,
    "password": password
}) 

print("Successfully logged in as User A!")

# Debugging
authenticated_user_id = response.user.id

storage_path = f"{user_id}/Chicken_Pasta.jpg"

print("Authenticated User ID:", authenticated_user_id)
print("Entered User ID:", user_id)
print("IDs match:", authenticated_user_id == user_id)
print("Upload path:", storage_path)

# 5. Upload image into User A's folder
file_path = "/Users/akmalhazim/Desktop/Chicken_Pasta.jpg"
storage_path = f"{user_id}/Chicken_Pasta.jpg"

with open(file_path, "rb") as image:
    result = supabase.storage.from_("recipe-images").upload(
        path=storage_path,
        file=image,
        file_options={
            "content-type": "image/jpeg",
            "upsert": "false"
        }
    )

print("Upload successful!")
print("Uploaded file:", storage_path)
