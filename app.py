# FitLabel – Main Application
# Flask app with database-backed saved scans
# Ready for PostgreSQL on Render, falls back to SQLite locally

import os
import uuid
from datetime import datetime, timezone

from flask import Flask, render_template, request, jsonify
from werkzeug.utils import secure_filename

from models import db, SavedScan
from ocr_engine import extract_text_from_image
from allergen_detector import AllergenDetector

# ── App Setup ────────────────────────────────────────────────────────────────

app = Flask(__name__)

# Secret key for sessions (set via environment variable in production)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-secret-change-me")

# Database: use DATABASE_URL env var (PostgreSQL on Render) or fall back to local SQLite
database_url = os.environ.get("DATABASE_URL", "")
if database_url.startswith("postgres://"):
    # Render uses 'postgres://' but SQLAlchemy needs 'postgresql://'
    database_url = database_url.replace("postgres://", "postgresql://", 1)
if not database_url:
    database_url = "sqlite:///" + os.path.join(os.path.dirname(__file__), "fitlabel.db")

app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# File uploads
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "static", "uploads")
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "bmp", "tiff", "webp"}

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

# Initialize database
db.init_app(app)

detector = AllergenDetector()


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# ── Create Tables ────────────────────────────────────────────────────────────

with app.app_context():
    db.create_all()


# ── Routes ───────────────────────────────────────────────────────────────────


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/scan", methods=["POST"])
def scan_label():
    """Upload an image, run OCR, and detect allergens/dietary flags."""
    if "image" not in request.files:
        return jsonify({"error": "No image provided"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": "File type not allowed"}), 400

    # Save uploaded file
    ext = file.filename.rsplit(".", 1)[1].lower()
    filename = f"{uuid.uuid4().hex}.{ext}"
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    file.save(filepath)

    # Run OCR
    extracted_text = extract_text_from_image(filepath)
    if not extracted_text.strip():
        return jsonify({
            "error": "Could not extract text from image. Try a clearer photo.",
            "image_url": f"/static/uploads/{filename}",
        }), 422

    # Get selected dietary filters from form
    filters = request.form.getlist("filters")
    if not filters:
        filters = ["allergens"]

    # Run allergen/dietary detection
    results = detector.analyze(extracted_text, filters)

    return jsonify({
        "scan_id": uuid.uuid4().hex[:12],
        "image_url": f"/static/uploads/{filename}",
        "extracted_text": extracted_text,
        "analysis": results,
        "filters_applied": filters,
        "scanned_at": datetime.now(timezone.utc).isoformat(),
    })


@app.route("/api/save", methods=["POST"])
def save_scan():
    """Save a scan result to the database."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    scan_entry = SavedScan(
        image_url=data.get("image_url", ""),
        extracted_text=data.get("extracted_text", ""),
        analysis=data.get("analysis", {}),
        filters_applied=data.get("filters_applied", []),
        notes=data.get("notes", ""),
    )
    db.session.add(scan_entry)
    db.session.commit()

    return jsonify({"message": "Scan saved", "scan": scan_entry.to_dict()})


@app.route("/api/saved", methods=["GET"])
def get_saved():
    """Retrieve all saved scans from the database."""
    scans = SavedScan.query.order_by(SavedScan.saved_at.desc()).all()
    return jsonify({"scans": [s.to_dict() for s in scans]})


@app.route("/api/saved/<int:scan_id>", methods=["DELETE"])
def delete_scan(scan_id):
    """Delete a saved scan from the database."""
    scan = SavedScan.query.get(scan_id)
    if not scan:
        return jsonify({"error": "Scan not found"}), 404

    db.session.delete(scan)
    db.session.commit()
    return jsonify({"message": "Scan deleted"})


@app.route("/api/filters", methods=["GET"])
def get_filters():
    """Return available dietary filter categories."""
    return jsonify({"filters": detector.get_available_filters()})


# ── Run ──────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
