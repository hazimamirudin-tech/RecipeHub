import os
from pathlib import Path
from uuid import uuid4

from flask import Flask, render_template, request, session, redirect, url_for, jsonify, flash
from flask_session import Session
from dotenv import load_dotenv
from supabase import create_client, Client
from flasgger import Swagger

# 1. Load environment Variables
env_path = Path(__file__).parent / ".env"
load_dotenv(env_path)

# 2. Retrieve Supabase Credentials
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")

# 3. Check Supabase Credentials
if not SUPABASE_URL or not SUPABASE_KEY:
    raise ValueError(
        "Supabase credentials are missing from Backend/.env"
    )

# 4. Connect to Supabase
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)
def add_signed_image_url(recipe, user_supabase):
    recipe["signed_image_url"] = None

    if recipe.get("image_url"):
        response = user_supabase.storage.from_("recipe-images").create_signed_url(
            recipe["image_url"],
            3600
        )

        recipe["signed_image_url"] = (
            response.get("signedURL")
            or response.get("signedUrl")
            or response.get("signed_url")
        )

    return recipe

# 5. Initialise Flask Application
app = Flask(
    __name__,
    template_folder="../Frontend",
    static_folder="../Frontend/static",
    static_url_path="/static"
)

app.config["SECRET_KEY"] = os.getenv("FLASK_SECRET_KEY")

if not app.config["SECRET_KEY"]:
    raise ValueError("FLASK_SECRET_KEY is missing from Backend/.env")

swagger_template = {
    "swagger": "2.0",
    "info": {
        "title": "RecipeHub API",
        "description": "API documentation for RecipeHub.",
        "version": "1.0.0"
    },
    "securityDefinitions": {
        "BearerAuth": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": "Enter: Bearer followed by your Supabase access token."
        }
    }
}

swagger = Swagger(app, template=swagger_template)

# Flask Session Configuration
app.config["SESSION_TYPE"] = "filesystem"
app.config["SESSION_PERMANENT"] = False

Session(app)

# 6. Homepage Route
@app.route("/")
def home():
    try:
        # Retrieve published recipes from Supabase
        response = (
            supabase.table("recipes")
            .select("*")
            .eq("visibility", "public")
            .limit(10)
            .execute()
        )

        recipes = response.data

        # Generate signed URLs for recipe images
        for recipe in recipes:
            try:
                add_signed_image_url(recipe, supabase)

            except Exception as e:
                print("Image error:", recipe["title"])
                print("Image path:", recipe.get("image_url"))
                print("Error:", e)

                recipe["signed_image_url"] = None

        # Retrieve username if user is logged in
        username = None

        if "user_id" in session:
            profile_response = (
                supabase.table("profiles")
                .select("username")
                .eq("id", session["user_id"])
                .execute()
            )

            if profile_response.data:
                username = profile_response.data[0]["username"]

        # Send data to HTML frontend
        return render_template(
            "index.html",
            recipes=recipes,
            username=username
        )

    except Exception as e:
        return f"Error retrieving recipes: {e}", 500

# 7. User Profile Route
@app.route("/profile", methods=["GET", "POST"])
def profile():

    # Check if user is logged in
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        # Create an authenticated Supabase client
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

        # Attach the logged-in user's access token
        user_supabase.auth.set_session(
            session["access_token"],
            session["refresh_token"]
        )

        # Handle profile updates
        if request.method == "POST":

            username = request.form.get("username")
            bio = request.form.get("bio")

            user_supabase.table("profiles").update({
                "username": username,
                "bio": bio
            }).eq("id", session["user_id"]).execute()

            return redirect(url_for("profile"))
        
        # Retrieve the user's profile from Supabase
        response = (
            user_supabase.table("profiles")
            .select("*")
            .eq("id", session["user_id"])
            .execute()
        )

        profile = response.data[0] if response.data else None

        # Retrieve user's own recipes
        my_recipes_response = (
            user_supabase.table("recipes")
            .select("*")
            .eq("user_id", session["user_id"])
            .order("created_at", desc=True)
            .execute()
        )

        my_recipes = my_recipes_response.data
        for recipe in my_recipes:
            add_signed_image_url(recipe, user_supabase)

        # Retrieve user's saved recipe records
        saved_response = (
            user_supabase.table("saved_recipes")
            .select("recipe_id")
            .eq("user_id", session["user_id"])
            .execute()
        )

        saved_recipe_ids = [item["recipe_id"] for item in saved_response.data]

        # Retrieve the actual saved recipes
        saved_recipes = []

        if saved_recipe_ids:
            saved_recipes_response = (
                user_supabase.table("recipes")
                .select("*")
                .in_("id", saved_recipe_ids)
                .execute()
            )

            saved_recipes = saved_recipes_response.data
            for recipe in saved_recipes:
                        add_signed_image_url(recipe, user_supabase)

        # Display profile page
        edit_mode = request.args.get("edit") == "1"
        
        return render_template(
            "profile.html",
            profile=profile,
            edit_mode=edit_mode,
            my_recipes=my_recipes,
            saved_recipes=saved_recipes
        )

    except Exception as e:
        return f"Error retrieving profile: {e}", 500

# 8. Sign Up Route
@app.route("/signup", methods=["GET", "POST"])
def signup():

    if request.method == "POST":

        # Get registration details from the form
        username = request.form.get("username")
        email = request.form.get("email")
        password = request.form.get("password")

        try:
            # Create a new Supabase Auth account
            response = supabase.auth.sign_up({
                "email": email,
                "password": password,
                "options": {
                    "data": {
                        "username": username
                    }
                }
            })

            flash(f"Account successfully created for {username}!", "success")
            return redirect(url_for("login"))

        except Exception as e:
            return f"Registration failed: {e}", 400

    return render_template("signup.html")  

# 9. Login Route
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        try:
            response = supabase.auth.sign_in_with_password({
                "email": email,
                "password": password
            })

            user = response.user

            session["user_id"] = user.id
            session["email"] = user.email
            session["access_token"] = response.session.access_token
            session["refresh_token"] = response.session.refresh_token

            # Redirect user to Dashboard
            return redirect(url_for("home"))

        except Exception as e:
            return f"Login failed: {e}", 401

    return render_template("login.html")

# 10. Dashboard Route
@app.route("/dashboard")
def dashboard():

    # Check whether a user is logged in
    if "user_id" not in session:
        return """
            <h2>Please log in first!</h2>
            <a href="/login">
                <button>Login</button>
            </a>

            <a href="/signup">
            <button>Sign Up</button>
            </a>
        """, 401

    # Diplay the logged-in user's information
    return f"""
        <h1>Welcome to RecipeHub Dashboard!</h1>
        <p>User ID: {session["user_id"]}<p>
        <p>Email: {session["email"]}<p>

        <br>

        <a href="/logout">
            <button>Logout</button>
        </a>
    """

# 11. Logout Route
@app.route("/logout")
def logout():

    # Remove the user's session
    session.clear()

    return redirect(url_for("home"))

# 12. Create a recipe
@app.route("/create-recipe", methods=["GET", "POST"])
def create_recipe():
    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":
        title = request.form.get("title")
        description = request.form.get("description")
        ingredients = request.form.get("ingredients")
        instructions = request.form.get("instructions")
        prep_time_minutes = request.form.get("prep_time_minutes")
        cook_time_minutes = request.form.get("cook_time_minutes")
        servings = request.form.get("servings")
        visibility = request.form.get("visibility")
        print("Submitted visibility:", visibility)

        try: 
            user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

            user_supabase.auth.set_session(
                session["access_token"],
                session["refresh_token"]
            )

            image_url = None

            image_file = request.files.get("recipe_image")

            if image_file and image_file.filename:

                allowed_types = {
                    "image/jpeg": "jpg",
                    "image/png": "png",
                    "image/webp": "webp"
                }

                content_type = image_file.mimetype

                if content_type not in allowed_types:
                    return "Invalid image format. Please upload JPG, PNG, or WebP", 400

                image_data = image_file.read()

                if len(image_data) > 5 * 1024 * 1024:
                    return "Image must not exceed 5 MB.", 400

                file_extension = allowed_types[content_type]
                file_name = f"{uuid4()}.{file_extension}"

                image_path = f"{session['user_id']}/{file_name}"

                print("STEP A: Starting image upload")
                print("User ID:", session["user_id"])
                print("Image path:", image_path)

                user_supabase.storage.from_("recipe-images").upload(
                    image_path,
                    image_data, {"content-type": content_type}
                )

                print("STEP B: Image upload successful")

                image_url = image_path

            print("STEP C: Startinig recipe database insert")
            
            created_recipe = user_supabase.table("recipes").insert({
                "user_id": session["user_id"],
                "title": title,
                "description": description,
                "ingredients": ingredients,
                "instructions": instructions,
                "prep_time_minutes": int(prep_time_minutes),
                "cook_time_minutes": int(cook_time_minutes),
                "servings": int(servings),
                "visibility": visibility,
                "image_url": image_url
            }).execute()

            print("STEP D: Recipe database insert successful")

            return redirect(url_for("recipe_details", recipe_id=created_recipe.data[0]["id"], source="profile"))

        except Exception as e:
            return f"Error creating recipe: {e}", 500

    return render_template("add_recipe.html")

@app.route("/recipe/<recipe_id>")
def recipe_details(recipe_id):

    try:
        # Use an authenticated client if the user is logged in
        if "user_id" in session:
            recipe_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

            recipe_supabase.auth.set_session(
                session["access_token"],
                session["refresh_token"]
            )
        else:
            recipe_supabase = supabase

        # Retrieve the selected recipe
        response = (
            recipe_supabase.table("recipes")
            .select("*")
            .eq("id", recipe_id)
            .execute()
        )

        if not response.data:
            return "Recipe not found or you don't have permission to view it.", 404

        recipe = response.data[0]
        add_signed_image_url(recipe, recipe_supabase)

        source = request.args.get("source", "home")
        
        return render_template(
            "recipe_details.html",
            recipe=recipe,
            source=source
        )

    except Exception as e:
        app.logger.exception("Error retrieving recipe")
        return f"Error retrieving recipe: {e}", 500

# Edit Recipes
@app.route("/edit-recipe/<int:recipe_id>", methods=["GET", "POST"])
def edit_recipe(recipe_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

        user_supabase.auth.set_session(
            session["access_token"],
            session["refresh_token"]
        )

        # Retrieve the recipe belonging to the logged-in user
        response = (
            user_supabase.table("recipes")
            .select("*")
            .eq("id", recipe_id)
            .eq("user_id", session["user_id"])
            .execute()
        )

        if not response.data:
            return "Recipe not found or you don't have permission to edit it.", 404

        recipe = response.data[0]

        # Handle form submission
        if request.method == "POST":

            # Get updated recipe details
            update_data = {
                "title": request.form.get("title"),
                "description": request.form.get("description"),
                "ingredients":  request.form.get("ingredients"),
                "instructions": request.form.get("instructions"),
                "prep_time_minutes": request.form.get("prep_time_minutes"),
                "cook_time_minutes": request.form.get("cook_time_minutes"),
                "servings": request.form.get("servings"),
                "visibility": request.form.get("visibility")
            }

            old_image_path = recipe.get("image_url")
            uploaded_file = request.files.get("recipe_image")

            # Upload a replacement image if the user selected one
            if uploaded_file and uploaded_file.filename:

                allowed_types = {
                    "image/jpeg": "jpg",
                    "image/png": "png",
                    "image/webp": "webp"
                }

                if uploaded_file.mimetype not in allowed_types:
                    return "Invalid image format. Please upload JPG, PNG or WebP.", 400

                image_data = uploaded_file.read()

                if len(image_data) > 5 * 1024 * 1024:
                    return "Image size must not exceed 5MB.", 400

                file_extension = allowed_types[uploaded_file.mimetype]
                file_name = f"{uuid4()}.{file_extension}"

                new_image_path = f"{session["user_id"]}/{file_name}"

                user_supabase.storage.from_("recipe-images").upload(
                    new_image_path,
                    image_data,
                    file_options={
                        "content-type": uploaded_file.mimetype
                    }
                )

                update_data["image_url"] = new_image_path

            # Update the recipe in Supabase
            user_supabase.table("recipes").update(
                update_data
            ).eq(
                "id", recipe_id
            ).eq(
                "user_id", session["user_id"]
            ).execute()

            # Remove the previous image after the recipe has been updated
            if (
                uploaded_file
                and uploaded_file.filename
                and old_image_path
            ):
                try:
                    user_supabase.storage.from_("recipe-images").remove([
                        old_image_path
                    ])
                except Exception:
                    pass

            return redirect(url_for(
                "recipe_details",
                recipe_id=recipe["id"],
                source="profile",
                edited=1
            ))

        # Generate a signed URL for the existing recipe image
        add_signed_image_url(recipe, user_supabase)

        return render_template(
            "edit_recipe.html",
            recipe=recipe
        )

    except Exception as e:
        return f"Error retrieving recipe for editing: {e}", 500

# 13. Saved Recipes
@app.route("/saved-recipes")
def saved_recipes():
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

        user_supabase.auth.set_session(
            session["access_token"],
            session["refresh_token"]
        )

        saved_response = (
            user_supabase.table("saved_recipes")
            .select("recipe_id")
            .eq("user_id", session["user_id"])
            .execute()
        )

        saved_recipe_ids = (
            item["recipe_id"] for item in saved_response.data
        )

        saved_recipes = []

        if saved_recipe_ids:
            recipe_response = (
                user_supabase.table("recipes")
                .select("*")
                .in_("id", saved_recipe_ids)
                .execute()
            )

            saved_recipes = recipe_response.data

            # Generate signed URLs for saved recipe images
            for recipe in saved_recipes:
                add_signed_image_url(recipe, user_supabase)

        return render_template(
            "saved_recipes.html",
            saved_recipes=saved_recipes
        )

    except Exception as e:
        return f"Error retrieving saved recipes: {e}", 500

@app.route("/save-recipe/<recipe_id>", methods=["POST"])
def save_recipe(recipe_id):
    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        user_supabase.postgrest.auth(session["access_token"])

        # Check whether the recipe is already saved
        existing = (
            user_supabase.table("saved_recipes")
            .select("*")
            .eq("user_id", session["user_id"])
            .eq("recipe_id", recipe_id)
            .execute()
        )

        if not existing.data:
            user_supabase.table("saved_recipes").insert({
                "user_id": session["user_id"],
                "recipe_id": recipe_id
            }).execute()

        source = request.form.get("source", "home")
        
        return redirect(
            url_for("recipe_details", recipe_id=recipe_id, source=source, saved=1)
        )

    except Exception as e:
        return f"Error saving recipe: {e}", 500

# Remove Saved Recipes
@app.route("/remove-saved-recipe/<int:recipe_id>", methods=["POST"])
def remove_saved_recipe(recipe_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        user_supabase.postgrest.auth(session["access_token"])

        recipe_response = (
            user_supabase.table("recipes")
            .select("title")
            .eq("id", recipe_id)
            .execute()
        )

        recipe_title = recipe_response.data[0]["title"]

        user_supabase.table("saved_recipes").delete().eq(
            "user_id", session["user_id"]
        ).eq(
            "recipe_id", recipe_id
        ).execute()

        return redirect(
            url_for("saved_recipes", removed=recipe_title)
        )

    except Exception as e:
        return f"Error removing saved recipe: {e}", 500

# Delete recipes
@app.route("/delete-recipe/<int:recipe_id>", methods=["POST"])
def delete_recipe(recipe_id):

    if "user_id" not in session:
        return redirect(url_for("login"))

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

        user_supabase.auth.set_session(
            session["access_token"],
            session["refresh_token"]
        )

        # Retrieve the recipe
        response = (
            user_supabase.table("recipes")
            .select("id, title, image_url")
            .eq("id", recipe_id)
            .eq("user_id", session["user_id"])
            .execute()
        )

        if not response.data:
            return "Recipe not found or you don't have permission to delete it.", 404

        recipe = response.data[0]

        # Delete the uploaded image, if one exists
        if recipe.get("image_url"):
            user_supabase.storage.from_("recipe-images").remove([
                recipe["image_url"]
            ])

        # Delete the recipe record
        user_supabase.table("recipes").delete().eq(
            "id", recipe_id
        ).eq(
            "user_id", session["user_id"]
        ).execute()

        return redirect(url_for("profile", deleted=recipe["title"]))

    except Exception as e:
        return f"Error deleting recipe: {e}", 500

# =========================================
# REST API
# =========================================

# =========================================
# 8.1 API Setup
# =========================================

# 8.1.1 API Health Check
@app.route("/api/health", methods=["GET"])
def api_health():
    """
    ---
    tags:
        - Health
    summary: Check API health
    description: Check whether the RecipeHub API is running.
    responses:
        200:
            description: API is running successfully.
            schema:
                type: object
                properties:
                    status:
                        type: string
                        example: success
                    message:
                        type: string
                        example: RecipeHub is running!
    """
    return jsonify({
        "status": "success",
        "message": "RecipeHub is running!"
    }), 200

# =========================================
# 8.2 - 8.6 RECIPE API ENDPOINTS
# =========================================

# 8.2.1 GET All Public Recipes API
@app.route("/api/recipes", methods=["GET"])
def api_get_recipes():
    """
    ---
    tags:
        - Recipes
    summary: Get all public recipes
    description: Retrieve all publicly available recipes.
    responses:
        200:
            description: Successfully retrieved public recipes.
            schema:
                type: object
                properties:
                    status:
                        type: string
                        example: success
                    data:
                        type: array
                        items:
                            type: object
                            properties:
                                id:
                                    type: integer
                                    example: 1
                                title:
                                    type: string
                                    example: Creamy Chicken Pasta
                                description:
                                    type: string
                                    example: A delicious creamy pasta recipe.
                                visibility:
                                    type: string
                                    example: public
        500:
            description: Internal server error.
    """

    try:
        response = (
            supabase.table("recipes")
            .select("*")
            .eq("visibility", "public")
            .order("created_at", desc=True)
            .execute()
        )

        return jsonify({
            "status": "success",
            "data": response.data
        }), 200

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# 8.3.1 GET Single Public Recipe API
@app.route("/api/recipes/<int:recipe_id>", methods=["GET"])
def api_get_single_recipe(recipe_id):
    """
    ---
    tags:
        - Recipes
    summary: Get a single recipe
    description: Retrieve a recipe by its ID. Public recipes are accessible to everyone. Private recipes are accessible only to their owners.
    parameters:
        - name: recipe_id
          in: path
          type: integer
          required: true
          description: ID of the recipe
    security:
        - BearerAuth: []
        - {}
    responses:
        200:
            description: Successfully retrieved recipe.
        401:
            description: Invalid authentication token.
        404:
            description: Recipe not found or not accessible.
        500:
            description: Internal server error.
    """

    try:
        # Check whether an access token was provided
        auth_header = request.headers.get("Authorization")
        user_id = None

        if auth_header:
            user_supabase, user, error = get_authenticated_supabase()

            if error:
                return error

            user_id = user.id

        # Retrieve the recipe
        db = user_supabase if user_id else supabase
        query = (
            db.table("recipes")
            .select("*")
            .eq("id", recipe_id)
        )

        response = query.execute()

        if not response.data:
            return jsonify({
                "status": "error",
                "message": "Recipe not found."
            }), 404

        recipe = response.data[0]

        # Allow public recipes or private recipes belonging to the owner
        if recipe["visibility"] != "public" and recipe["user_id"] != user_id:
            return jsonify({
                "status": "error",
                "message": "Recipe not found."
            }), 404

        return jsonify({
            "status": "success",
            "data": recipe
        }), 200

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# 8.4.1 POST Create Recipe API
@app.route("/api/recipes", methods=["POST"])
def api_create_recipe():
    """
    ---
    tags:
        - Recipes
    summary: Create a new recipe
    description: Create a recipe for the authenticated user.
    security:
        - BearerAuth: []
    parameters:
        - in: body
          name: body
          required: true
          description: Recipe information.
          schema:  
            type: object
            required:
                - title
                - description
                - ingredients
                - instructions
            properties:
                title:
                    type: string
                    example: Creamy Chicken Pasta
                description:
                    type: string
                    example: A delicious creamy pasta recipe.
                ingredients:
                    type: string
                    example: Chicken, pasta, cream, garlic.
                instructions:
                    type: string
                    example: Cook pasta, prepare sauce, and combine.
                prep_time_minutes:
                    type: integer
                    example: 15
                cook_time_minutes:
                    type: integer
                    example: 30
                servings:
                    type: integer
                    example: 2
                visibility:
                    type: string
                    enum:
                        - public
                        - private
                    example: public
    responses:
        201:
            description: Recipe created successfully.
        400:
            description: Invalid recipe information.
        401:
            description: Authentication required.
        500:
            description: Internal server error.
    """
    try:
        # Authenticate user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error

        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify({
                "status": "error",
                "message": "Request body must be a valid JSON object."
            }), 400

        # Check required fields
        required_fields = ["title", "description", "ingredients", "instructions"]

        for field in required_fields:
            if not isinstance(data.get(field), str) or not data[field].strip():
                return jsonify({
                    "status": "error",
                    "message": f"{field} is required and must be valid text."
                }), 400

        # Validate cooking and preparation times
        for field in ["prep_time_minutes", "cook_time_minutes"]:
            value = data.get(field)

            if value is not None:
                if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                    return jsonify({
                        "status": "error",
                        "message": f"{field} must be a non-negative integer."
                    }), 400

        # Validate servings
        servings = data.get("servings")

        if servings is not None:
            if not isinstance(servings, int) or isinstance(servings, bool) or servings <= 0:
                return jsonify({
                    "status": "error",
                    "message": "servings must be a positive integer."
                }), 400

        # Validate visibility
        visibility = data.get("visibility", "public")

        if visibility not in ["public", "private"]:
            return jsonify({
                "status": "error",
                "message": "visibility must be either public or private."
            }), 400

        response = (
            user_supabase.table("recipes")
            .insert({
                "user_id": user.id,
                "title": data["title"],
                "description": data["description"],
                "ingredients": data["ingredients"],
                "instructions": data["instructions"],
                "prep_time_minutes": data.get("prep_time_minutes"),
                "cook_time_minutes": data.get("cook_time_minutes"),
                "servings": data.get("servings"),
                "visibility": data.get("visibility", "public")     
            })
            .execute()
        )

        return jsonify({
            "status": "success",
            "message": "Recipe created successfully.",
            "data": response.data[0]
        }), 201

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# 8.5.1 PUT Update Recipe API
@app.route("/api/recipes/<int:recipe_id>", methods={"PUT"})
def api_update_recipe(recipe_id):
    """
    ---
    tags:
        - Recipes
    summary: Update an existing recipe
    description: Update recipe information belonging to the authenticated user.
    security:
        - BearerAuth: []
    parameters:
        - name: recipe_id
          in: path
          type: integer
          required: true
          description: ID of the recipe to update.
        - in: body 
          name: body
          required: true
          description: Fields to update. At least one valid field is required.
          schema:
            type: object
            properties:
                title:
                    type: string
                    example: Creamy Chicken Pasta Updated
                description:
                    type: string
                    example: An updated delicious pasta recipe.
                ingredients:
                    type: string
                    example: Chicken, pasta, cream, garlic, cheese.
                instructions:
                    type: string
                    example: Cook pasta, prepare sauce, and combine.
                prep_time_minutes:
                    type: integer
                    example: 20
                cook_time_minutes:
                    type: integer
                    example: 35
                servings:
                    type: integer
                    example: 4
                visibility:
                    type: string
                    enum:
                        - public
                        - private
                    example: private
    responses:
        200:
            description: Recipe updated successfully.
        400:
            description: Invalid update information.
        401:
            description: Authentication required.
        404:
            description: Recipe not found or not owned by the user.
        500:
            description: Internal server error.
    """
    try:
        # Authenticate user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error

        data = request.get_json()

        if not isinstance(data, dict):
            return jsonify({
                "status": "error",
                "message": "Request body must be a valid JSON object."
            }), 400

        allowed_fields = ["title", "description", "ingredients", "instructions", "prep_time_minutes",
                          "cook_time_minutes", "servings", "visibility"]

        update_data = {
            field: data[field]
            for field in allowed_fields
            if field in data
        }

        # Validate text fields
        text_fields = ["title", "description", "ingredients", "instructions"]

        for field in text_fields:
            if field in update_data:
                if not isinstance(update_data[field], str) or not update_data[field].strip():
                    return jsonify({
                        "status": "error",
                        "message": f"{field} must contain valid text."
                    }), 400

        # Validate preparation and cooking times
        for field in ["prep_time_minutes", "cook_time_minutes"]:
            if field in update_data:
                value = update_data[field]

                if value is not None:
                    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
                        return jsonify({
                            "status": "error",
                            "message": f"{field} must be a non-negative integer."
                        }), 400

        # Validate servings
        if "servings" in update_data:
            value = update_data["servings"]

            if value is not None:
                if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
                    return jsonify({
                        "status": "error",
                        "message": "servings must be a positive integer."
                    }), 400

        # Validate visibility
        if "visibility" in update_data:
            if update_data["visibility"] not in ["public", "private"]:
                return jsonify({
                    "status": "error",
                    "message": "visibility must be either public or private."
                }), 400

        if not update_data:
            return jsonify({
                "status": "error",
                "message": "No valid fields provided for update."
            }), 400

        # Update only the authenticated user's recipe
        response = (
            user_supabase.table("recipes")
            .update(update_data)
            .eq("id", recipe_id)
            .eq("user_id", user.id)
            .execute()
        )

        if not response.data:
            return jsonify({
                "status": "error",
                "message": "Recipe not found or you are not authorized to update it."
            }), 404

        return jsonify({
            "status": "success",
            "message": "Recipe updated successfully.",
            "data": response.data[0]
        }), 200

    except Exception as e:
        print("API Erro:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500
        
# 8.6.1 DELETE Recipe API
@app.route("/api/recipes/<int:recipe_id>", methods=["DELETE"])
def api_delete_recipe(recipe_id):
    """
    ---
    tags:
        - Recipes
    summary: Delete a recipe
    description: Delete a recipe belonging to the authenticated user.
    security:
        - BearerAuth: []
    parameters:
        - name: recipe_id
          in: path
          type: integer
          required: true
          description: ID of the recipe to delete
    responses:
        200:
            description: Recipe deleted successfully.
        401:
            description: Authentication required.
        404:
            description: Recipe not found or not owned by the user.
        500:
            description: Internal server error.
    """
    try:
        # Authenticate the user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error
        
        # Check whether the recipe belongs to this user
        recipe_response = (
            user_supabase.table("recipes")
            .select("id, image_url")
            .eq("id", recipe_id)
            .eq("user_id", user.id)
            .execute()
        )

        if not recipe_response.data:
            return jsonify({
                "status": "error",
                "message": "Recipe not found or you are not authorized to delete it."
            }), 404

        # Delete the recipe from Supabase Database
        response = (
            user_supabase.table("recipes")
            .delete()
            .eq("id", recipe_id)
            .eq("user_id", user.id)
            .execute()
        )

        return jsonify({
            "status": "success",
            "message": "Recipe deleted successfully."
        }), 200

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# =========================================
# 8.7 SAVED RECIPES API ENDPOINTS
# =========================================

# 8.7.1 GET Saved Recipes API
@app.route("/api/saved-recipes", methods=["GET"])
def api_get_saved_recipes():
    """
    ---
    tags:
        - Saved Recipes
    summary: Get saved recipes
    description: Retrieve all recipes saved by the authenticated user.
    security:
        - BearerAuth: []
    responses:
        200:
            description: Successfully retrieved saved recipes.
            schema:
                type: object
                properties:
                    status:
                        type: string
                        example: success
                    data:
                        type: array
                        items:
                            type: object
                            properties:
                                user_id:
                                    type: string
                                    example: 123e4567-e89b-12d3-a456-426614175000
                                recipe_id:
                                    type: integer
                                    example: 15
                                created_at:
                                    type: string
                                    example: "2026-12-25T10:00:00+00:00"
        401:
            description: Authentication required.
        500:
            description: Internal server error.
    """

    try:
        # Authenticate the user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error

        # Retireve only this user's saved recipes
        response = (
            user_supabase.table("saved_recipes")
            .select("*")
            .eq("user_id", user.id)
            .execute()
        )

        return jsonify({
            "status": "success",
            "data": response.data
        }), 200

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# 8.7.2 POST Save Recipe API
@app.route("/api/saved-recipes", methods=["POST"])
def api_save_recipe():
    """
    ---
    tags:
        - Saved Recipes
    summary: Save a recipe
    description: Save a recipe to the authenticated user's saved recipes.
    security:
        - BearerAuth: []
    parameters:
        - in: body
          name: body
          required: true
          description: Recipe ID to save.
          schema:
            type: object
            required:
                - recipe_id
            properties:
                recipe_id:
                    type: integer
                    example: 15
    responses:
        201:
            description: Recipe saved successfully.
        400:
            description: Invalid recipe ID.
        401:
            description: Authentication required.
        404:
            description: Recipe not found or not accessible.
        500:
            description: Internal server error.  
    """
    try:
        # Authenticate the user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error

        data = request.get_json()

        # Validate recipe_id
        if not isinstance(data, dict) or "recipe_id" not in data:
            return jsonify({
                "status": "error",
                "message": "A valid JSON object containing recipe_id is required."  
            }), 400

        recipe_id = data["recipe_id"]

        if not isinstance(recipe_id, int) or isinstance(recipe_id, bool) or recipe_id <= 0:
            return jsonify({
                "status": "error",
                "message": "recipe_id must be a positive integer."
            }), 400

        # Check whether the recipe exists and is accessible
        recipe_response = (
            user_supabase.table("recipes")
            .select("id")
            .eq("id", recipe_id)
            .execute()
        )

        if not recipe_response.data:
            return jsonify({
                "status": "error",
                "message": "Recipe not found."
            }), 404

        # Save the recipe for the authenticated user
        response = (
            user_supabase.table("saved_recipes")
            .insert({
                "user_id": user.id,
                "recipe_id": recipe_id
            })
            .execute()
        )

        return jsonify({
            "status": "success",
            "message": "Recipe saved successfully.",
            "data": response.data[0]
        }), 201

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# 8.7.3 DELETE Saved Recipe API
@app.route("/api/saved-recipes/<int:recipe_id>", methods=["DELETE"])
def api_remove_saved_recipes(recipe_id):
    """
    ---
    tags:
        - Saved Recipes 
    summary: Remove a saved recipe
    description: Remove a recipe from the authenticated user's saved recipes without deleting the original recipe.
    security:
        - BearerAuth: []
    parameters:
        - name: recipe_id
          in: path
          type: integer
          required: true
          description: ID of the recipe to remove from saved recipes.
    responses:
        200:
            description: Saved recipe removed successfully.
        401:
            description: Authentication required.
        404:
            description: Saved recipe not found.
        500:
            description: Internal server error.  
    """
    try:
        # Authenticate the user
        user_supabase, user, error = get_authenticated_supabase()

        if error:
            return error

        # Check whether this user has saved the recipe
        saved_response = (
            user_supabase.table("saved_recipes")
            .select("*")
            .eq("recipe_id", recipe_id)
            .eq("user_id", user.id)
            .execute()
        )

        if not saved_response.data:
            return jsonify({
                "status": "error",
                "message": "Saved recipe not found."
            }), 404

        # Delete only this user's saved recipe record
        response = (
            user_supabase.table("saved_recipes")
            .delete()
            .eq("recipe_id", recipe_id)
            .eq("user_id", user.id)
            .execute()
        )

        return jsonify({
            "status": "success",
            "message": "Saved recipe removed successfully."
        }), 200

    except Exception as e:
        print("API Error:", e)
        return jsonify({
            "status": "error",
            "message": "An unexpected error occured."
        }), 500

# =========================================
# 8.8 - 8.9 API AUTHENTICATION, VALIDATION
# AND ERROR HANDLING
# =========================================

# 8.8.1 API Authentication & Authorization
def get_authenticated_supabase():
    access_token = request.headers.get("Authorization")

    if not access_token or not access_token.startswith("Bearer "):
        return None, None, (jsonify({
            "status": "error",
            "message": "Authentication required."
        }), 401)

    access_token = access_token.split(" ", 1)[1]

    try:
        user_supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

        user_response = user_supabase.auth.get_user(access_token)

        user_supabase.postgrest.auth(access_token)

        return user_supabase, user_response.user, None

    except Exception as e:
        return None, None, (jsonify({
            "status": "error",
            "message": "Invalid or expired access token."
        }), 401)

# 14. Run Flask Application
if __name__ == "__main__":
    app.run(debug=True)