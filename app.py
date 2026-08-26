"""
Unified entry point: a single Flask app with a landing page offering two
buttons — "Task 1: Search Engine" and "Task 2: Document Clustering" — each
loading its own UI, both served by this one running process.

Run (from the project root):
    python app.py

Then open http://127.0.0.1:5000
  - Landing page:        http://127.0.0.1:5000/
  - Task 1 (Search):     http://127.0.0.1:5000/task1/
  - Task 2 (Clustering): http://127.0.0.1:5000/task2/
"""
import logging
from flask import Flask, render_template

from task1_search_engine.routes import bp as task1_bp
from task1_search_engine.scheduler import start_scheduler
from task1_search_engine.search_engine import get_engine as get_task1_engine

from task2_clustering.routes import bp as task2_bp

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

app = Flask(__name__)
app.register_blueprint(task1_bp)
app.register_blueprint(task2_bp)


@app.route("/")
def landing():
    return render_template("landing.html")


if __name__ == "__main__":
    # Warm up Task 1's TF-IDF index and start its weekly auto-crawl in the
    # background for as long as this process keeps running.
    get_task1_engine()
    start_scheduler()

    app.run(host="127.0.0.1", port=5000, debug=True, use_reloader=False)
