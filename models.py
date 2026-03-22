"""
Database models for FitLabel.
Uses Flask-SQLAlchemy with PostgreSQL (production) or SQLite (local dev).

To add user accounts later:
  1. Create a User model in this file
  2. Add a user_id foreign key to SavedScan
  3. Filter queries by user_id in app.py
"""

from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class SavedScan(db.Model):
    """Scans saved for later reference."""
    __tablename__ = "saved_scans"

    id = db.Column(db.Integer, primary_key=True)
    # user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    # ^ Uncomment and add User model when login is implemented
    image_url = db.Column(db.String(500), default="")
    extracted_text = db.Column(db.Text, default="")
    analysis = db.Column(db.JSON, default=dict)
    filters_applied = db.Column(db.JSON, default=list)
    notes = db.Column(db.Text, default="")
    saved_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "image_url": self.image_url,
            "extracted_text": self.extracted_text,
            "analysis": self.analysis,
            "filters_applied": self.filters_applied,
            "notes": self.notes,
            "saved_at": self.saved_at.isoformat() if self.saved_at else None,
        }
