# import joblib
# import numpy as np
# import csv
# from datetime import datetime

# model = joblib.load('models/et0_prediction_model.pkl')

# def predict_irrigation(data):
#     X = np.array([[float(data['tempmin']), float(data['tempmax']), float(data['humidity'])]])
#     et0 = model.predict(X)[0]
#     decision = "Irrigation Needed" if et0 > 3.5 else "No Irrigation"

#     # with open('data/history.csv', 'a', newline='') as file:
#     #     writer = csv.writer(file)
#     #     writer.writerow([datetime.now(), data['tempmin'], data['tempmax'], data['humidity'], et0, decision])

#     with open('data/history.csv', 'a', newline='') as file:
#         writer = csv.writer(file)
#         writer.writerow([
#             datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
#             data['tempmin'],
#             data['tempmax'],
#             data['humidity'],
#             round(et0, 2),
#             decision
#         ])

#     return {"ET0": round(et0, 2), "Decision": decision}
import joblib
import numpy as np
import csv
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt
import io
import base64

data_model = joblib.load('models/model.pkl')
model = data_model['model']

def predict_irrigation(data):
    now = datetime.now()
    month = now.month

    X = np.array([[float(data['tempmin']),
                   float(data['tempmax']),
                   float(data['pressure']),
                   float(data['humidity']),
                   month]])

    et0 = model.predict(X)[0]
    decision = "Irrigation Needed" if et0 > 3.5 else "No Irrigation"

    with open('data/history.csv', 'a', newline='') as file:
        writer = csv.writer(file)
        writer.writerow([
            now.strftime("%Y-%m-%d %H:%M:%S"),
            data['tempmin'],
            data['tempmax'],
            data['pressure'],
            data['humidity'],
            month,
            round(et0, 2),
            decision
        ])

    return {"ET0": round(et0, 2), "Decision": decision}

def get_prediction_history_graph():
    try:
        df = pd.read_csv('data/history.csv', names=["datetime", "tempmin", "tempmax", "pressure", "humidity", "month", "ET0", "Decision"], header=None)
    except FileNotFoundError:
        return None

    df['datetime'] = pd.to_datetime(df['datetime'])
    plt.figure(figsize=(10, 5))
    plt.plot(df['datetime'], df['ET0'], marker='o', label='ET0 Predicted')
    plt.axhline(y=3.5, color='r', linestyle='--', label='Threshold')
    plt.legend()
    plt.title('ET0 Prediction History')
    plt.xlabel('Date')
    plt.ylabel('ET0 (mm/day)')
    plt.xticks(rotation=45)
    plt.tight_layout()

    img = io.BytesIO()
    plt.savefig(img, format='png')
    plt.close()
    img.seek(0)
    graph_url = base64.b64encode(img.getvalue()).decode()
    return f"data:image/png;base64,{graph_url}"

def get_prediction_history():
    try:
        df = pd.read_csv('data/history.csv', header=0, names=["datetime", "tempmin", "tempmax", "pressure", "humidity", "month", "ET0", "Decision"])
        return df
    except FileNotFoundError:
        return pd.DataFrame(columns=["datetime", "tempmin", "tempmax", "pressure", "humidity", "month", "ET0", "Decision"])
