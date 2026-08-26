"""
Optional standalone runner for JUST Task 1 (CHCT Search Engine) on its own
port, if you don't want the combined single-window app.

Run (from the project root, as a module, so relative imports resolve):
    python -m task1_search_engine.app

Then open http://127.0.0.1:5001

For the combined app with a landing page + buttons for both Task 1 and
Task 2, run the root-level `app.py` instead (`python app.py` from the
project root).
"""
from flask import Flask, redirect

from .routes import bp as task1_bp
from .scheduler import start_scheduler
from .search_engine import get_engine


def create_standalone_app():
    app = Flask(__name__)
    app.register_blueprint(task1_bp)

    @app.route("/", endpoint="landing")
    def landing():
        return redirect("/task1/")

    return app


if __name__ == "__main__":
    get_engine()
    start_scheduler()
    app = create_standalone_app()
    app.run(host="127.0.0.1", port=5001, debug=True, use_reloader=False)
