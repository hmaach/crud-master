import os

from flask import Flask, jsonify

from .models import db
from .routes import movies


def create_app():
    app = Flask(__name__)
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        f"postgresql://{os.environ['INVENTORY_DB_USER']}:{os.environ['INVENTORY_DB_PASSWORD']}"
        f"@localhost:5432/{os.environ['INVENTORY_DB_NAME']}"
    )
    # Accept both /api/movies and /api/movies/
    app.url_map.strict_slashes = False

    db.init_app(app)
    with app.app_context():
        db.create_all()

    app.register_blueprint(movies)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"message": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"message": "Method not allowed"}), 405

    return app
