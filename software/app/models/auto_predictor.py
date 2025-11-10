import pandas as pd
import joblib
from datetime import datetime
import numpy as np

MODEL_PATH = "models/model.pkl"

# Load dictionary
loaded = joblib.load(MODEL_PATH)

# Extract the ML model
model = loaded["model"]

def predict_from_sensor_data(temp_max, temp_min, pressure, humidity, month):
    # month = datetime.now().month
    X = pd.DataFrame([{
        "tempmax": temp_max,
        "tempmin": temp_min,
        "pressure": pressure,
        "humidity": humidity,
        "month": month
    }])
    y_pred = model.predict(X)[0]
    return y_pred
