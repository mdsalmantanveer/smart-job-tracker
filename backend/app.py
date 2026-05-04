from datetime import datetime
from functools import wraps
from io import StringIO
import csv
import os
import re

from bson import ObjectId
from bson.errors import InvalidId
from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request, session
from flask_cors import CORS
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash


load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "dev-secret-key")
CORS(app, supports_credentials=True)

MONGO_URI = os.getenv("MONGO_URI")
MONGO_DB_NAME = os.getenv("MONGO_DB_NAME", "smart_job_tracker")

client = MongoClient(MONGO_URI)
db = client[MONGO_DB_NAME]
users_collection = db["users"]
jobs_collection = db["jobs"]

VALID_STATUSES = {"Applied", "Interview", "Selected", "Rejected"}


def setup_indexes():
    """Create useful indexes when the app starts."""
    users_collection.create_index("email", unique=True)
    jobs_collection.create_index([("user_id", 1), ("company", 1)])


def serialize_job(job):
    """Convert a MongoDB job document into JSON-friendly data."""
    return {
        "id": str(job["_id"]),
        "company": job["company"],
        "role": job["role"],
        "date": job["date"],
        "status": job["status"],
        "created_at": job.get("created_at", ""),
    }


def current_user_id():
    return session.get("user_id")


def object_id_or_none(value):
    """Safely convert a URL id string into a MongoDB ObjectId."""
    try:
        return ObjectId(value)
    except InvalidId:
        return None


def csv_safe(value):
    """Prevent spreadsheet apps from treating exported text as formulas."""
    text = str(value)
    if text.startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


def login_required(route_function):
    @wraps(route_function)
    def wrapper(*args, **kwargs):
        if not current_user_id():
            return jsonify({"error": "Please log in first."}), 401
        return route_function(*args, **kwargs)

    return wrapper


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"})


@app.route("/api/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    if not name or not email or not password:
        return jsonify({"error": "Name, email, and password are required."}), 400

    if len(password) < 6:
        return jsonify({"error": "Password must be at least 6 characters."}), 400

    user = {
        "name": name,
        "email": email,
        "password_hash": generate_password_hash(password),
        "created_at": datetime.utcnow().isoformat(),
    }

    try:
        result = users_collection.insert_one(user)
    except DuplicateKeyError:
        return jsonify({"error": "An account with this email already exists."}), 409

    session["user_id"] = str(result.inserted_id)
    session["user_name"] = name
    return jsonify({"message": "Registration successful.", "user": {"name": name, "email": email}}), 201


@app.route("/api/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "").strip().lower()
    password = data.get("password", "")

    user = users_collection.find_one({"email": email})
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid email or password."}), 401

    session["user_id"] = str(user["_id"])
    session["user_name"] = user["name"]
    return jsonify({"message": "Login successful.", "user": {"name": user["name"], "email": user["email"]}})


@app.route("/api/auth/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"message": "Logged out successfully."})


@app.route("/api/auth/me", methods=["GET"])
def me():
    if not current_user_id():
        return jsonify({"user": None})

    mongo_id = object_id_or_none(current_user_id())
    if not mongo_id:
        session.clear()
        return jsonify({"user": None})

    user = users_collection.find_one({"_id": mongo_id})
    if not user:
        session.clear()
        return jsonify({"user": None})

    return jsonify({"user": {"name": user["name"], "email": user["email"]}})


@app.route("/api/jobs", methods=["GET"])
@login_required
def get_jobs():
    status = request.args.get("status", "").strip()
    search = request.args.get("search", "").strip()

    query = {"user_id": current_user_id()}
    if status:
        if status not in VALID_STATUSES:
            return jsonify({"error": "Invalid status value."}), 400
        query["status"] = status
    if search:
        query["company"] = {"$regex": re.escape(search), "$options": "i"}

    jobs = jobs_collection.find(query).sort("created_at", -1)
    return jsonify({"jobs": [serialize_job(job) for job in jobs]})


@app.route("/api/jobs", methods=["POST"])
@login_required
def add_job():
    data = request.get_json() or {}
    company = data.get("company", "").strip()
    role = data.get("role", "").strip()
    date = data.get("date", "").strip()
    status = data.get("status", "").strip()

    if not company or not role or not date or not status:
        return jsonify({"error": "Company, role, date, and status are required."}), 400

    if status not in VALID_STATUSES:
        return jsonify({"error": "Invalid status value."}), 400

    job = {
        "user_id": current_user_id(),
        "company": company,
        "role": role,
        "date": date,
        "status": status,
        "created_at": datetime.utcnow().isoformat(),
    }
    result = jobs_collection.insert_one(job)
    job["_id"] = result.inserted_id

    return jsonify({"message": "Job added.", "job": serialize_job(job)}), 201


@app.route("/api/jobs/<job_id>", methods=["PUT"])
@login_required
def update_job(job_id):
    mongo_id = object_id_or_none(job_id)
    if not mongo_id:
        return jsonify({"error": "Invalid job id."}), 400

    data = request.get_json() or {}
    update_data = {}

    for field in ["company", "role", "date", "status"]:
        value = data.get(field)
        if value is not None:
            update_data[field] = value.strip()

    required_fields = ["company", "role", "date", "status"]
    if any(field in update_data and not update_data[field] for field in required_fields):
        return jsonify({"error": "Company, role, date, and status cannot be blank."}), 400

    if "status" in update_data and update_data["status"] not in VALID_STATUSES:
        return jsonify({"error": "Invalid status value."}), 400

    if not update_data:
        return jsonify({"error": "No fields provided for update."}), 400

    result = jobs_collection.update_one(
        {"_id": mongo_id, "user_id": current_user_id()},
        {"$set": update_data},
    )

    if result.matched_count == 0:
        return jsonify({"error": "Job not found."}), 404

    job = jobs_collection.find_one({"_id": mongo_id, "user_id": current_user_id()})
    return jsonify({"message": "Job updated.", "job": serialize_job(job)})


@app.route("/api/jobs/<job_id>", methods=["DELETE"])
@login_required
def delete_job(job_id):
    mongo_id = object_id_or_none(job_id)
    if not mongo_id:
        return jsonify({"error": "Invalid job id."}), 400

    result = jobs_collection.delete_one({"_id": mongo_id, "user_id": current_user_id()})
    if result.deleted_count == 0:
        return jsonify({"error": "Job not found."}), 404
    return jsonify({"message": "Job deleted."})


@app.route("/api/dashboard", methods=["GET"])
@login_required
def dashboard():
    pipeline = [
        {"$match": {"user_id": current_user_id()}},
        {"$group": {"_id": "$status", "count": {"$sum": 1}}},
    ]
    counts = {status: 0 for status in VALID_STATUSES}
    total = 0

    for item in jobs_collection.aggregate(pipeline):
        counts[item["_id"]] = item["count"]
        total += item["count"]

    return jsonify({"total": total, "counts": counts})


@app.route("/api/jobs/export", methods=["GET"])
@login_required
def export_jobs_csv():
    jobs = jobs_collection.find({"user_id": current_user_id()}).sort("created_at", -1)
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["Company", "Role", "Date", "Status"])

    for job in jobs:
        writer.writerow(
            [
                csv_safe(job["company"]),
                csv_safe(job["role"]),
                csv_safe(job["date"]),
                csv_safe(job["status"]),
            ]
        )

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=job_applications.csv"},
    )


@app.route("/api/resume-feedback", methods=["POST"])
@login_required
def resume_feedback():
    data = request.get_json() or {}
    resume_text = data.get("resume_text", "").lower()
    job_description = data.get("job_description", "").lower()

    if not resume_text or not job_description:
        return jsonify({"error": "Resume text and job description are required."}), 400

    keywords = {
        word.strip(".,:;!?()[]{}")
        for word in job_description.split()
        if len(word.strip(".,:;!?()[]{}")) > 4
    }
    matched = sorted([word for word in keywords if word in resume_text])
    missing = sorted([word for word in keywords if word not in resume_text])
    score = round((len(matched) / len(keywords)) * 100) if keywords else 0

    return jsonify(
        {
            "score": score,
            "matched_keywords": matched[:20],
            "missing_keywords": missing[:20],
            "tip": "Add truthful missing keywords only when they match your real skills and experience.",
        }
    )


@app.route("/")
def home():
    return "Smart Job Tracker Backend is running 🚀"


if __name__ == "__main__":
    setup_indexes()
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
