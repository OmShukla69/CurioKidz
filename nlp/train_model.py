import csv
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import joblib

# Load dataset manually from CSV
questions = []
topics = []

with open("training_data.csv", "r", encoding="utf-8") as f:
    reader = csv.reader(f)
    next(reader)  # skip header
    for row in reader:
        questions.append(row[0])
        topics.append(row[1])

# Vectorizer
vectorizer = TfidfVectorizer()
X_vectors = vectorizer.fit_transform(questions)

# Train model
model = LogisticRegression()
model.fit(X_vectors, topics)

# Save model + vectorizer
joblib.dump(model, "classifier_model.pkl")
joblib.dump(vectorizer, "vectorizer.pkl")

print("Model Trained & Saved Successfully!")
