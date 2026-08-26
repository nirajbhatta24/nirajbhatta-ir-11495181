import os
from pathlib import Path
from dotenv import load_dotenv

# Project root
ROOT_DIR = Path(__file__).resolve().parent.parent

# Load .env file
load_dotenv(ROOT_DIR / ".env")

# MongoDB settings
MONGO_URI = os.getenv(
    "MONGO_URI",
    "mongodb://localhost:27017"
)

DB_NAME = os.getenv(
    "TASK2_DB_NAME",
    "doc_clustering"
)

DOCUMENTS_COLLECTION = "documents"

# Data folder
DATA_DIR = Path(__file__).resolve().parent / "data"

# Model folder
MODELS_DIR = Path(__file__).resolve().parent / "models"
MODELS_DIR.mkdir(exist_ok=True)

# Required coursework categories
CATEGORIES = [
    "economics",
    "entertainment",
    "politics",
]

# K-Means requires 3 clusters
N_CLUSTERS = 3

# Maximum TF-IDF features
MAX_FEATURES = 500

# Saved model files
VECTORIZER_PATH = MODELS_DIR / "tfidf_vectorizer.joblib"
KMEANS_PATH = MODELS_DIR / "kmeans_model.joblib"
CLUSTER_LABELS_PATH = MODELS_DIR / "cluster_labels.joblib"