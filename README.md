
# 🍽️ RecipeHub

A full-stack recipe-sharing web application built with **Python, Flask and Supabase**.

**Live Demo:** [RecipeHub](https://recipehub-rvlt.onrender.com)
**GitHub Repository:** [hazimamirudin-tech/RecipeHub](https://github.com/hazimamirudin-tech/RecipeHub)

## 📖 About the Project

RecipeHub is a web application where registered users can create, manage and share their favourite recipes.

Users can explore community recipes, save recipes they like, and manage their own personal recipe collections.

This project was developed to practise backend development, database integration, authentication, REST API development and cloud deployment.

## ✨ Features

- **User Authentication** – User registration, login and logout.
- **User Profiles** – Personal profile pages for managing recipes.
- **Recipe Management** – Create, view, edit and delete recipes.
- **Recipe Visibility** – Choose between public and private recipes.
- **Recipe Images** – Upload and display recipe images.
- **Saved Recipes** – Save and remove favourite recipes.
- **Community Recipes** – Browse publicly shared recipes.
- **Search Functionality** – Search recipes by title.
- **REST API** – API endpoints for recipe and saved-recipe operations.
- **API Documentation** – Interactive API documentation using Swagger UI.

## 🛠️ Technologies Used

| Category           | Technology                    |
| ------------------ | ----------------------------- |
| Backend            | Python, Flask                 |
| Frontend           | HTML, CSS, JavaScript, Jinja2 |
| Database           | Supabase (PostgreSQL)         |
| Authentication     | Supabase Auth                 |
| File Storage       | Supabase Storage              |
| API Documentation  | Flasgger / Swagger            |
| Session Management | Flask-Session                 |
| Deployment         | Render                        |
| Version Control    | Git and GitHub                |

## 🗂️ Project Structure

```text
RecipeHub/
│
├── Backend/
│   ├── app.py
│   ├── requirements.txt
│   ├── .env
│   ├── Testings/
│   └── flask_session/
│
├── Frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css
│   │   └── js/
│   │       └── script.js
│   │
│   ├── index.html
│   ├── login.html
│   ├── signup.html
│   ├── profile.html
│   ├── recipe_details.html
│   ├── add_recipe.html
│   ├── edit_recipe.html
│   └── saved_recipes.html
│
└── .gitignore
```

## ⚙️ Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/hazimamirudin-tech/RecipeHub.git
cd RecipeHub
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

Activate it:

**macOS / Linux**

```bash
source .venv/bin/activate
```

**Windows**

```bash
.venv\Scripts\activate
```

### 3. Install dependencies

```bash
pip install -r Backend/requirements.txt
```

### 4. Configure environment variables

Create a `.env` file inside the `Backend/` directory.

Add the following variables:

```env
SUPABASE_URL=your_supabase_project_url
SUPABASE_KEY=your_supabase_publishable_key
FLASK_SECRET_KEY=your_flask_secret_key
```

Replace the placeholder values with your own credentials.

### 5. Run the application

```bash
cd Backend
python app.py
```

Open the application at:

`http://127.0.0.1:5000`

## 📡 API Documentation

RecipeHub provides REST API endpoints for application health checks, recipe management and saved-recipe operations.

| Method | Endpoint               | Description                |
| ------ | ---------------------- | -------------------------- |
| GET    | `/api/health`        | Check API health           |
| GET    | `/api/recipes`       | Retrieve recipes           |
| GET    | `/api/recipes/<id>`  | Retrieve a specific recipe |
| POST   | `/api/recipes`       | Create a recipe            |
| PUT    | `/api/recipes/<id>`  | Update a recipe            |
| DELETE | `/api/recipes/<id>`  | Delete a recipe            |
| GET    | `/api/saved-recipes` | Retrieve saved recipes     |
| POST   | `/api/saved-recipes` | Save a recipe              |
| DELETE | `/api/saved-recipes` | Remove a saved recipe      |

Interactive API documentation is available through Swagger UI at `/apidocs/` when the application is running.

## 🔐 Security

- Environment variables are used to manage application credentials.
- Supabase Row Level Security (RLS) policies control database access.
- Private recipe images are stored in a private Supabase Storage bucket.
- Signed image URLs are generated for authorised image access.
- Authentication is required for protected application operations.
- User permissions are enforced to prevent unauthorised access to other users' private recipes.

**Note:** Never commit your actual `.env` file or private credentials to GitHub.

## ☁️ Deployment

RecipeHub is deployed using **Render** and connected to the GitHub repository for deployment from the `main` branch.

Supabase provides the backend database, authentication and image storage services.

**Live Application:** [https://recipehub-rvlt.onrender.com](https://recipehub-rvlt.onrender.com)

## 🎯 Project Objectives

This project demonstrates practical experience in:

- Building a web application using Flask and Python.
- Integrating a backend application with Supabase.
- Implementing authentication and access control.
- Developing and testing REST APIs.
- Managing file uploads and cloud storage.
- Using Git and GitHub for version control.
- Deploying a Python web application to a cloud hosting platform.

---

**Developed as a personal portfolio project.**
