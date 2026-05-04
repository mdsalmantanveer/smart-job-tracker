# Smart Job Tracker

Smart Job Tracker is a beginner-friendly full-stack web app for tracking job and internship applications.

## Features

- Register and login with securely hashed passwords
- Add, edit, delete, search, and filter applications
- Dashboard counts for Applied, Interview, Selected, and Rejected statuses
- Export applications as CSV
- Simple resume feedback using keyword matching
- Separate `frontend` and `backend` folders

## Project Structure

```text
smart-job-tracker/
+-- backend/
|   +-- app.py
|   +-- requirements.txt
|   +-- .env.example
+-- frontend/
|   +-- index.html
|   +-- styles.css
|   +-- app.js
+-- README.md
```

## 1. Start MongoDB

Install MongoDB Community Server, then start MongoDB locally.

Default local connection:

```text
mongodb://localhost:27017
```

The app will create and use a database named:

```text
smart_job_tracker
```

## 2. Run the Backend

Open a terminal in the project folder.

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python app.py
```

The backend runs at:

```text
http://localhost:5000
```

If your MongoDB connection is different, edit `backend/.env`:

```text
MONGO_URI=mongodb://localhost:27017
MONGO_DB_NAME=smart_job_tracker
SECRET_KEY=replace-this-with-a-long-random-secret
```

## 3. Run the Frontend

Open `frontend/index.html` in your browser.

For a simple local server, you can also run:

```bash
cd frontend
python -m http.server 3000
```

Then open:

```text
http://localhost:3000
```

## API Endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| POST | `/api/auth/register` | Create account |
| POST | `/api/auth/login` | Login |
| POST | `/api/auth/logout` | Logout |
| GET | `/api/auth/me` | Check current user |
| GET | `/api/jobs` | List jobs with optional `search` and `status` |
| POST | `/api/jobs` | Add job |
| PUT | `/api/jobs/<job_id>` | Edit job |
| DELETE | `/api/jobs/<job_id>` | Delete job |
| GET | `/api/dashboard` | Dashboard counts |
| GET | `/api/jobs/export` | Download CSV |
| POST | `/api/resume-feedback` | Basic keyword feedback |

## Notes for Beginners

- Keep MongoDB running before starting Flask.
- Passwords are never stored directly. The backend stores password hashes using Werkzeug.
- The resume feedback feature is simple keyword matching, not a real AI model.
- Use a stronger `SECRET_KEY` before deploying anywhere public.
