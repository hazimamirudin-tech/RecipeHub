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
user_a_id = "e1f8f113-70fe-471f-8fc8-10f8ffa2bfbf"
storage_path = f"{user_a_id}/Chicken_Pasta.jpg"

# Local replacement image
file_path = "/Users/akmalhazim/Desktop/Chicken_Pasta.jpg"

print("Attempring to update User A's image...")

try:
    with open(file_path, "rb") as image:
        result = supabase.storage.from_("recipe-images").update(
            path=storage_path,
            file=image,
            file_options={
                "content-type": "image/jpeg"
            }
        )

    print("User B updated User A's image!")

except Exception as e:
    print("Access denied! User B cannot update User A's image.")
    print("Error:", e)