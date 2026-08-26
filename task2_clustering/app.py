"""
Standalone Task 2 Flask application.

Run:

python -m task2_clustering.app

Open:

http://127.0.0.1:5002
"""

from flask import (
    Flask,
    redirect,
)

from .routes import (
    bp as task2_bp,
)


def create_app():

    app = Flask(__name__)

    app.register_blueprint(
        task2_bp
    )

    @app.route("/")
    def landing():

        return redirect(
            "/task2/"
        )

    return app


if __name__ == "__main__":

    app = create_app()

    app.run(

        host="127.0.0.1",

        port=5002,

        debug=True,

        use_reloader=False,
    )