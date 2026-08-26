"""
Task 2 - New Document Prediction

Prediction pipeline:

User document
    |
    v
Preprocessing
    |
    v
Saved TF-IDF Vectorizer
    |
    v
Saved K-Means Model
    |
    v
Predicted Cluster
    |
    v
Predicted Category

Run example:

python -m task2_clustering.predict "The government announced new economic policies"
"""

import sys
import joblib

from .config import (
    VECTORIZER_PATH,
    KMEANS_PATH,
    CLUSTER_LABELS_PATH,
)

from .preprocessing import preprocess


_vectorizer = None
_kmeans = None
_cluster_labels = None


def _load_artifacts():
    """
    Load trained Task 2 model files.
    """

    global _vectorizer
    global _kmeans
    global _cluster_labels

    if _vectorizer is not None:
        return

    # Check vectorizer
    if not VECTORIZER_PATH.exists():

        raise RuntimeError(
            "TF-IDF vectorizer not found.\n"
            "Run:\n"
            "python -m task2_clustering.train_cluster"
        )

    # Check KMeans
    if not KMEANS_PATH.exists():

        raise RuntimeError(
            "K-Means model not found.\n"
            "Run:\n"
            "python -m task2_clustering.train_cluster"
        )

    # Check label mapping
    if not CLUSTER_LABELS_PATH.exists():

        raise RuntimeError(
            "Cluster label mapping not found.\n"
            "Run:\n"
            "python -m task2_clustering.train_cluster"
        )

    # Load models
    _vectorizer = joblib.load(
        VECTORIZER_PATH
    )

    _kmeans = joblib.load(
        KMEANS_PATH
    )

    _cluster_labels = joblib.load(
        CLUSTER_LABELS_PATH
    )


def predict_category(text):
    """
    Predict cluster/category for new text.

    Returns:

    {
        "cluster_id": 0,
        "predicted_category": "economics",
        "distances_to_centroids": {
            0: 0.5,
            1: 1.2,
            2: 1.4
        }
    }
    """

    if not text or not text.strip():

        raise RuntimeError(
            "Please enter some text."
        )

    # Load trained models
    _load_artifacts()

    # ---------------------------------------------
    # STEP 1: PREPROCESS
    # ---------------------------------------------

    processed_text = preprocess(text)

    if not processed_text:

        raise RuntimeError(
            "The entered document contains "
            "no useful words after preprocessing."
        )

    # ---------------------------------------------
    # STEP 2: TF-IDF TRANSFORM
    # ---------------------------------------------

    vector = _vectorizer.transform(
        [processed_text]
    )

    # Debugging information
    expected_features = (
        _kmeans.n_features_in_
    )

    actual_features = vector.shape[1]

    print()
    print(
        f"Prediction TF-IDF features: "
        f"{actual_features}"
    )

    print(
        f"K-Means expected features: "
        f"{expected_features}"
    )

    # Safety check
    if actual_features != expected_features:

        raise RuntimeError(
            "\nModel feature mismatch detected.\n\n"
            f"Vectorizer produces "
            f"{actual_features} features.\n"
            f"K-Means expects "
            f"{expected_features} features.\n\n"
            "Delete the old model files and "
            "run training again:\n\n"
            "python -m task2_clustering.train_cluster"
        )

    # ---------------------------------------------
    # STEP 3: PREDICT CLUSTER
    # ---------------------------------------------

    cluster_id = int(
        _kmeans.predict(vector)[0]
    )

    # ---------------------------------------------
    # STEP 4: DISTANCE TO EACH CENTROID
    # ---------------------------------------------

    distances = (
        _kmeans.transform(vector)[0]
    )

    distances_dictionary = {}

    for index, distance in enumerate(
        distances
    ):

        distances_dictionary[
            int(index)
        ] = float(distance)

    # ---------------------------------------------
    # STEP 5: HUMAN READABLE CATEGORY
    # ---------------------------------------------

    predicted_category = (
        _cluster_labels.get(
            cluster_id,
            f"cluster_{cluster_id}",
        )
    )

    return {

        "cluster_id":
            cluster_id,

        "predicted_category":
            predicted_category,

        "distances_to_centroids":
            distances_dictionary,
    }


def main():

    if len(sys.argv) < 2:

        print()
        print(
            "Usage:"
        )

        print(
            'python -m task2_clustering.predict '
            '"your document text here"'
        )

        return

    text = " ".join(
        sys.argv[1:]
    )

    try:

        result = predict_category(
            text
        )

        print()
        print("=" * 60)
        print("TASK 2 PREDICTION")
        print("=" * 60)

        print()
        print(
            f"Input document:\n{text}"
        )

        print()
        print(
            f"Predicted cluster: "
            f"{result['cluster_id']}"
        )

        print(
            f"Predicted category: "
            f"{result['predicted_category'].title()}"
        )

        print()
        print(
            "Distances to centroids:"
        )

        for cluster, distance in (
            result[
                "distances_to_centroids"
            ].items()
        ):

            print(
                f"Cluster {cluster}: "
                f"{distance:.4f}"
            )

    except Exception as error:

        print()
        print("Prediction error:")
        print(error)


if __name__ == "__main__":
    main()