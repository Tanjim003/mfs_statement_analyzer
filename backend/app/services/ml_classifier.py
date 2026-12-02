import pandas as pd
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATASET_PATH = PROJECT_ROOT / "data" / "transaction.csv"


def train_model():

    data = pd.read_csv(DATASET_PATH)

    X = data["text"]
    y = data["category"]

    vectorizer = TfidfVectorizer(
        lowercase=True
    )

    X_tfidf = vectorizer.fit_transform(X)

    model = LogisticRegression(max_iter=1000)

    model.fit(X_tfidf, y)

    return vectorizer, model


if __name__ == "__main__":

    vectorizer, model = train_model()

    test_texts = [
        "Pizza Restaurant",
        "Agora Supermarket",
        "Uber Ride",
        "Daraz",
        "Popular Pharmacy"
    ]

    test_vectors = vectorizer.transform(test_texts)

    predictions = model.predict(test_vectors)

    for text, prediction in zip(test_texts, predictions):
        print(f"{text} -> {prediction}")