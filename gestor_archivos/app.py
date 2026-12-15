import os

from flask import Flask, jsonify, request

import extensions as xt
from config import Config


def create_app(overrides=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if overrides:
        app.config.update(overrides)
    os.makedirs(app.config["UPLOAD_DIR"], exist_ok=True)
    xt.init_extensions(app)

    from api import bp as api_bp
    from web import bp as web_bp
    app.register_blueprint(api_bp)
    app.register_blueprint(web_bp)

    @app.template_filter("filesize")
    def filesize(n):
        for unit in ("B", "KB", "MB", "GB"):
            if n < 1024 or unit == "GB":
                return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
            n /= 1024

    @app.errorhandler(413)
    def too_large(_):
        mb = app.config["MAX_CONTENT_LENGTH"] // (1024 * 1024)
        if request.path.startswith("/api/"):
            return jsonify(error=f"Archivo demasiado grande (máx. {mb} MB)"), 413
        return f"Archivo demasiado grande (máx. {mb} MB)", 413

    return app


if __name__ == "__main__":
    create_app().run(debug=True)
