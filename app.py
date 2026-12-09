import os
from flask import Flask, jsonify, send_from_directory
from werkzeug.security import generate_password_hash
from .config import Config
from .models import db, User, Network
from .routes.api import bp, load_snapshot
from .services.sample import sample_snapshot

FRONTEND = os.path.join(os.path.dirname(__file__), "..", "frontend")


def create_app(config=None):
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    if config: app.config.update(config)
    db.init_app(app)
    try:                       # migrations (Flask-Migrate): `flask --app backend.app db init/migrate/upgrade`
        from flask_migrate import Migrate
        Migrate(app, db)
    except ImportError:
        pass
    app.register_blueprint(bp)

    @app.errorhandler(404)
    def nf(e): return jsonify({"error": {"message": "not found", "code": 404}}), 404

    @app.errorhandler(500)
    def ise(e): return jsonify({"error": {"message": "internal error", "code": 500}}), 500

    @app.after_request
    def headers(r):
        r.headers["X-Content-Type-Options"] = "nosniff"
        if app.config["ALLOWED_ORIGIN"]:
            r.headers["Access-Control-Allow-Origin"] = app.config["ALLOWED_ORIGIN"]
            r.headers["Access-Control-Allow-Headers"] = "Authorization, Content-Type"
        return r

    @app.get("/")
    def index(): return send_from_directory(FRONTEND, "index.html")

    @app.get("/<path:p>")
    def static_files(p): return send_from_directory(FRONTEND, p)

    with app.app_context():
        db.create_all()
        if app.config["ENABLE_DEMO_USER"] and not User.query.filter_by(username="demo").first():
            u = User(username="demo", password_hash=generate_password_hash("demo12345"))
            db.session.add(u); db.session.commit()
            n = Network(user_id=u.id, name="Sample Lab"); db.session.add(n); db.session.commit()
            load_snapshot(n, sample_snapshot())
    return app


if __name__ == "__main__":
    create_app().run(debug=os.getenv("FLASK_DEBUG", "0") == "1", port=int(os.getenv("PORT", "5000")))
