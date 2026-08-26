"""
Flask routes for Task 2.

URL:

http://127.0.0.1:5000/task2/
"""

from flask import (
    Blueprint,
    render_template,
    request,
)

from .predict import predict_category

from .db import (
    get_documents_collection,
)


bp = Blueprint(

    "task2",

    __name__,

    template_folder="templates",

    static_folder="static",

    static_url_path="/static",

    url_prefix="/task2",
)


CATEGORY_DISPLAY = {

    "economics":
        "Economics",

    "entertainment":
        "Entertainment",

    "politics":
        "Politics",
}


@bp.route(
    "/",
    methods=["GET", "POST"],
)
def home():

    result = None

    error = None

    text = ""

    collection = (
        get_documents_collection()
    )

    if request.method == "POST":

        text = request.form.get(
            "document",
            "",
        ).strip()

        if not text:

            error = (
                "Please enter a document "
                "or sentence."
            )

        else:

            try:

                prediction = (
                    predict_category(text)
                )

                category_key = (
                    prediction[
                        "predicted_category"
                    ]
                )

                display_name = (
                    CATEGORY_DISPLAY.get(
                        category_key,
                        category_key.title(),
                    )
                )

                # Retrieve sample documents
                # from predicted category
                examples_cursor = (
                    collection
                    .find(
                        {
                            "category":
                                category_key
                        },
                        {
                            "text": 1,
                            "_id": 0,
                        },
                    )
                    .limit(3)
                )

                examples = [
                    item["text"]
                    for item
                    in examples_cursor
                ]

                result = {

                    "category":
                        display_name,

                    "cluster_id":
                        prediction[
                            "cluster_id"
                        ],

                    "distances":
                        prediction[
                            "distances_to_centroids"
                        ],

                    "examples":
                        examples,
                }

            except Exception as exception:

                print(
                    "Task 2 prediction error:",
                    exception,
                )

                error = str(exception)

    # Number of stored documents
    try:

        total_docs = (
            collection.count_documents({})
        )

    except Exception:

        total_docs = 0

    return render_template(

        "task2_index.html",

        result=result,

        error=error,

        text=text,

        total_docs=total_docs,
    )