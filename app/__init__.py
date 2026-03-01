from flask import Flask
from .models import db
from .routes import bp as api_bp
from .config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)
    db.init_app(app)

    app.register_blueprint(api_bp, url_prefix='/api')

    # Debug: list routes
    print("Registered Routes:")
    for rule in app.url_map.iter_rules():
        print(rule)

    return app
