
from dotenv import load_dotenv
import os

load_dotenv()

MODEL_PATH = os.getenv("MODEL_PATH")
PORT = int(os.getenv("PORT", 5000))










from flask import Flask, request, jsonify
from flask_cors import CORS
import joblib
import re
import sys
import pandas as pd
from url_features import extract_features_from_url  # your existing extractor

print("✅ Starting Flask app...")

# Load models
try:
    email_model = joblib.load("phishing_model.pkl")
    vectorizer = joblib.load("tfidf_vectorizer.pkl")
    domain_model = joblib.load("domain_rf_model.pkl")
    print("✅ Models loaded successfully!")
except Exception as e:
    print(f"❌ Error loading model(s): {e}")
    sys.exit(1)

app = Flask(__name__)
CORS(app)

def clean_text(text):
    text = re.sub(r"http\S+|www\S+|https\S+", '', text)
    text = re.sub(r'\@[A-Za-z0-9_]+|\#','', text)
    text = re.sub(r'[^A-Za-z0-9 ]+', ' ', text)
    text = text.lower().strip()
    return text

# --- EMAIL PREDICTION ---
@app.route('/predict_email', methods=['POST'])
def predict_email():
    data = request.get_json()
    subject = data.get('subject', '')
    body = data.get('body', '')
    urls = data.get('urls', '')

    combined = f"{subject} {body} {urls}"
    cleaned = clean_text(combined)
    vectorized = vectorizer.transform([cleaned])
    prediction = email_model.predict(vectorized)[0]
    result = "Phishing Email ⚠️" if prediction == 1 else "Legitimate Email ✅"
    return jsonify({'result': result})

# --- DOMAIN PREDICTION ---
@app.route('/predict_domain', methods=['POST'])
def predict_domain():
    data = request.get_json()
    domain = data.get('domain', '').strip()

    if not domain:
        return jsonify({'result': '❌ No domain provided.'}), 400

    try:
        features = extract_features_from_url(domain)  # your function
        df = pd.DataFrame([features])
        pred = domain_model.predict(df)[0]
        result = "Phishing ❌" if pred == 1 else "Legit ✅"
        return jsonify({'result': result})
    except Exception as e:
        return jsonify({'result': f'❌ Error predicting domain: {e}'})

if __name__ == '__main__':
    app.run(debug=True)
