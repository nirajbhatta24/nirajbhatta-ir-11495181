"""
Task 2 - Document Clustering Training

The model uses:

1. Text preprocessing
2. TF-IDF vectorisation
3. K-Means with 3 clusters
4. One-to-one mapping between clusters and:
   - Economics
   - Entertainment
   - Politics

K-Means itself remains unsupervised.
The known labels are used only after training
to interpret and evaluate the clusters.
"""

from collections import Counter, defaultdict

import joblib
import numpy as np

from scipy.optimize import linear_sum_assignment

from sklearn.cluster import KMeans

from sklearn.feature_extraction.text import (
    TfidfVectorizer,
)

from sklearn.metrics import (
    silhouette_score,
)

from .config import (
    N_CLUSTERS,
    CATEGORIES,
    VECTORIZER_PATH,
    KMEANS_PATH,
    CLUSTER_LABELS_PATH,
)

from .db import get_documents_collection

from .preprocessing import preprocess


def create_unique_cluster_mapping(
    cluster_assignments,
    true_categories,
):
    """
    Creates a one-to-one mapping between
    K-Means clusters and the three coursework
    categories.

    Example:

    Cluster 0 -> Economics
    Cluster 1 -> Entertainment
    Cluster 2 -> Politics

    The Hungarian algorithm finds the assignment
    that gives the greatest agreement with the
    known category labels.

    The category labels are NOT used during
    K-Means training.
    """

    category_names = list(CATEGORIES)

    # ---------------------------------------------
    # Build contingency matrix
    # ---------------------------------------------

    matrix = np.zeros(
        (
            N_CLUSTERS,
            len(category_names),
        ),
        dtype=int,
    )

    for cluster_id, category in zip(
        cluster_assignments,
        true_categories,
    ):

        if category not in category_names:
            continue

        category_index = (
            category_names.index(category)
        )

        matrix[
            int(cluster_id),
            category_index
        ] += 1

    print()
    print("=" * 70)
    print("CLUSTER/CATEGORY DISTRIBUTION")
    print("=" * 70)

    print()

    header = (
        "Cluster".ljust(12)
        + "Economics".ljust(16)
        + "Entertainment".ljust(18)
        + "Politics".ljust(12)
    )

    print(header)

    print("-" * 58)

    for cluster_id in range(N_CLUSTERS):

        print(
            str(cluster_id).ljust(12)
            + str(matrix[cluster_id][0]).ljust(16)
            + str(matrix[cluster_id][1]).ljust(18)
            + str(matrix[cluster_id][2]).ljust(12)
        )

    # ---------------------------------------------
    # Hungarian assignment
    # ---------------------------------------------
    #
    # linear_sum_assignment minimises cost.
    # We want to maximise category matches,
    # therefore we use negative counts.
    # ---------------------------------------------

    row_indices, column_indices = (
        linear_sum_assignment(-matrix)
    )

    cluster_labels = {}

    for cluster_index, category_index in zip(
        row_indices,
        column_indices,
    ):

        cluster_labels[
            int(cluster_index)
        ] = category_names[
            int(category_index)
        ]

    # Safety fallback
    unused_categories = [
        category
        for category in category_names
        if category
        not in cluster_labels.values()
    ]

    for cluster_id in range(N_CLUSTERS):

        if cluster_id not in cluster_labels:

            if unused_categories:

                cluster_labels[
                    cluster_id
                ] = unused_categories.pop(0)

            else:

                cluster_labels[
                    cluster_id
                ] = f"cluster_{cluster_id}"

    return cluster_labels, matrix


def train():

    print()
    print("=" * 70)
    print("TASK 2 - K-MEANS DOCUMENT CLUSTERING")
    print("=" * 70)

    # ---------------------------------------------
    # STEP 1
    # Load documents from MongoDB
    # ---------------------------------------------

    collection = (
        get_documents_collection()
    )

    documents = list(
        collection.find(
            {},
            {
                "text": 1,
                "category": 1,
            },
        )
    )

    print()
    print(
        f"Documents found: "
        f"{len(documents)}"
    )

    if len(documents) < N_CLUSTERS:

        raise RuntimeError(
            "Not enough documents found.\n"
            "Run:\n\n"
            "python -m "
            "task2_clustering.build_dataset"
        )

    # ---------------------------------------------
    # STEP 2
    # Keep coursework categories only
    # ---------------------------------------------

    valid_documents = []

    for document in documents:

        category = document.get(
            "category"
        )

        text = document.get(
            "text",
            "",
        )

        if (
            category in CATEGORIES
            and text.strip()
        ):

            valid_documents.append(
                document
            )

    documents = valid_documents

    print(
        f"Valid coursework documents: "
        f"{len(documents)}"
    )

    # ---------------------------------------------
    # STEP 3
    # Show category counts
    # ---------------------------------------------

    category_counts = Counter(
        document["category"]
        for document in documents
    )

    print()
    print("Documents per category:")

    for category in CATEGORIES:

        print(
            f"{category.title()}: "
            f"{category_counts.get(category, 0)}"
        )

    # Make sure all categories exist
    for category in CATEGORIES:

        if category_counts.get(
            category,
            0,
        ) == 0:

            raise RuntimeError(
                f"No {category} documents "
                f"were found in MongoDB."
            )

    # ---------------------------------------------
    # STEP 4
    # Preprocess
    # ---------------------------------------------

    raw_texts = [
        document["text"]
        for document in documents
    ]

    true_categories = [
        document["category"]
        for document in documents
    ]

    print()
    print("Preprocessing documents...")

    processed_texts = [
        preprocess(text)
        for text in raw_texts
    ]

    # Remove empty processed documents
    final_texts = []
    final_categories = []

    for processed, category in zip(
        processed_texts,
        true_categories,
    ):

        if processed.strip():

            final_texts.append(
                processed
            )

            final_categories.append(
                category
            )

    processed_texts = final_texts
    true_categories = final_categories

    # ---------------------------------------------
    # STEP 5
    # TF-IDF
    # ---------------------------------------------

    print()
    print("Building TF-IDF vectors...")

    vectorizer = TfidfVectorizer(

        max_features=500,

        min_df=1,

        max_df=0.95,

        sublinear_tf=True,

        ngram_range=(1, 2),

        norm="l2",
    )

    X = vectorizer.fit_transform(
        processed_texts
    )

    print(
        f"TF-IDF matrix: "
        f"{X.shape}"
    )

    # ---------------------------------------------
    # STEP 6
    # K-Means
    # ---------------------------------------------

    print()
    print(
        "Training K-Means with "
        "3 clusters..."
    )

    kmeans = KMeans(

        n_clusters=N_CLUSTERS,

        random_state=42,

        n_init=50,

        max_iter=500,
    )

    cluster_assignments = (
        kmeans.fit_predict(X)
    )

    print(
        "K-Means training completed."
    )

    # ---------------------------------------------
    # STEP 7
    # Unique cluster/category mapping
    # ---------------------------------------------

    cluster_labels, matrix = (
        create_unique_cluster_mapping(
            cluster_assignments,
            true_categories,
        )
    )

    print()
    print("=" * 70)
    print("FINAL UNIQUE CLUSTER MAPPING")
    print("=" * 70)

    for cluster_id in sorted(
        cluster_labels
    ):

        print(
            f"Cluster {cluster_id}"
            f" -> "
            f"{cluster_labels[cluster_id].title()}"
        )

    # Confirm all 3 labels are present
    mapped_categories = set(
        cluster_labels.values()
    )

    required_categories = set(
        CATEGORIES
    )

    if mapped_categories != required_categories:

        raise RuntimeError(
            "Cluster mapping failed. "
            "All three categories were "
            "not assigned."
        )

    # ---------------------------------------------
    # STEP 8
    # Evaluation
    # ---------------------------------------------

    if (
        len(
            set(cluster_assignments)
        )
        > 1
    ):

        silhouette = (
            silhouette_score(
                X,
                cluster_assignments,
            )
        )

    else:

        silhouette = float(
            "nan"
        )

    correct = 0

    for cluster_id, actual_category in zip(
        cluster_assignments,
        true_categories,
    ):

        predicted_category = (
            cluster_labels[
                int(cluster_id)
            ]
        )

        if (
            predicted_category
            == actual_category
        ):

            correct += 1

    accuracy = (
        correct
        / len(true_categories)
    )

    print()
    print("=" * 70)
    print("EVALUATION")
    print("=" * 70)

    print(
        f"Silhouette score: "
        f"{silhouette:.4f}"
    )

    print(
        f"Mapped clustering accuracy: "
        f"{accuracy:.2%}"
    )

    print(
        f"Correct mappings: "
        f"{correct}/"
        f"{len(true_categories)}"
    )

    # ---------------------------------------------
    # STEP 9
    # Save models
    # ---------------------------------------------

    print()
    print("=" * 70)
    print("SAVING MODEL FILES")
    print("=" * 70)

    joblib.dump(
        vectorizer,
        VECTORIZER_PATH,
    )

    joblib.dump(
        kmeans,
        KMEANS_PATH,
    )

    joblib.dump(
        cluster_labels,
        CLUSTER_LABELS_PATH,
    )

    print()
    print(
        f"Saved vectorizer:\n"
        f"{VECTORIZER_PATH}"
    )

    print()
    print(
        f"Saved K-Means model:\n"
        f"{KMEANS_PATH}"
    )

    print()
    print(
        f"Saved cluster mapping:\n"
        f"{CLUSTER_LABELS_PATH}"
    )

    print()
    print("=" * 70)
    print("TRAINING SUCCESSFUL")
    print("=" * 70)


if __name__ == "__main__":
    train()