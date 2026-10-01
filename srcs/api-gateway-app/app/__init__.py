from flask import Flask, jsonify

from .routes import gateway


def create_app():
    app = Flask(__name__)
    # Accept both /api/billing and /api/billing/
    app.url_map.strict_slashes = False
    app.register_blueprint(gateway)

    @app.errorhandler(404)
    def not_found(error):
        return jsonify({"message": "Not found"}), 404

    @app.errorhandler(405)
    def method_not_allowed(error):
        return jsonify({"message": "Method not allowed"}), 405

    return app
