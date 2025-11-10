from flask import Flask, render_template, redirect, url_for, request, session, flash, jsonify
from flask_mail import Mail
import pandas as pd
from utils.config import Config
from utils import auth, email_sender
from models.predictor import predict_irrigation, get_prediction_history_graph, get_prediction_history
from flask import abort
import json 
from datetime import datetime
import os
from models.auto_predictor import predict_from_sensor_data
from utils.water_calc import calculate_water
from utils.roles_access import role_required 

# Initialisation Flask
app = Flask(__name__)
app.config.from_object(Config)

# Initialisation mail
mail = Mail(app)
email_sender.init_mail(mail)  # <-- Assure que le module peut utiliser `mail.send(...)`

# Sécurité
app.secret_key = app.config['SECRET_KEY']

# ========== Routes principales ==========
@app.context_processor
def inject_year():
    return {'current_year': datetime.now().year}


@app.route('/')
def home():
    return render_template('home.html')


@app.route('/about')
def about():
    return render_template('about.html')


@app.route('/contact', methods=['GET', 'POST'])
def contact():
    if request.method == 'POST':
        email_sender.handle_contact_form(request.form)
        flash("Your message has been sent.")
        return redirect(url_for('contact'))
    return render_template('contact.html')


@app.route('/admin/dashboard')
@role_required(['admin'])
def admin_dashboard():
    # if session.get('role') != 'admin':
    #     return abort(403)
    with open(Config.USERS_FILE) as f:
        users = json.load(f)
    return render_template('admin_dashboard.html', users=users)


@app.route('/admin/toggle/<username>', methods=['POST'])
@role_required(['admin'])
def toggle_user(username):
    # if session.get('role') != 'admin':
    #     return abort(403)
    with open(Config.USERS_FILE) as f:
        users = json.load(f)
    for u in users:
        if u['username'] == username:
            u['active'] = not u.get('active', True)
    with open(Config.USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)
    return redirect(url_for('admin_dashboard'))


@app.route('/admin/delete/<username>', methods=['POST'])
@role_required(['admin'])
def delete_user(username):
    # if session.get('role') != 'admin':
    #     return abort(403)
    with open(Config.USERS_FILE) as f:
        users = json.load(f)
    users = [u for u in users if u['username'] != username]
    with open(Config.USERS_FILE, 'w') as f:
        json.dump(users, f, indent=4)
    return redirect(url_for('admin_dashboard'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    return auth.login(request)


@app.route('/signup', methods=['GET', 'POST'])
def signup():
    return auth.signup(request)


@app.route('/logout')
def logout():
    session.clear()
    flash("You have been logged out.")
    return redirect(url_for('login'))


@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
      return redirect(url_for('login'))
    return render_template('dashboard.html')


@app.route('/decision', methods=['GET', 'POST'])
@role_required(['user','admin-manual','admin-iot','admin'])
def decision():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    if request.method == 'POST':
        data = request.form.to_dict()
        prediction = predict_irrigation(data)
        return render_template('decision.html', result=prediction)
    return render_template('decision.html')


@app.route('/history')
@role_required(['user','admin-manual','admin-iot','admin'])
def history():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    df = get_prediction_history()
    return render_template('history.html', table=df.to_dict(orient='records'))


file_path = 'data/sensor_data.csv'
# @app.route('/upload', methods=['POST'])
# def upload_sensor_data():
#     try:
#         data = request.get_json(force=True)
#         required_fields = [
#             'timestamp', 'temperature', 'temperature_min',
#             'temperature_max', 'humidity', 'pressure', 'soil_moisture'
#         ]
#         if not all(field in data for field in required_fields):
#             return {'error': 'Champs manquants'}, 400
#         file_exists = os.path.exists(file_path)
#         with open(file_path, 'a') as f:
#             if not file_exists:
#                 f.write(','.join(required_fields) + '\n')
#             f.write(','.join(str(data[field]) for field in required_fields) + '\n')
#         return {'status': 'success'}, 200
#     except Exception as e:
#         return {'error': str(e)}, 500


@app.route('/sensor-history')
@role_required(['admin-iot','admin'])
def sensor_history():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    if not os.path.exists(file_path):
        return render_template('sensor_history.html', table=[])
    df = pd.read_csv(file_path)
    return render_template('sensor_history.html', table=df.to_dict(orient='records'))


PICO_STATE_FILE = 'pico_state.txt'
# Load state at startup
try:
    with open(PICO_STATE_FILE, 'r') as f:
        pico_active = f.read().strip() == 'True'
except FileNotFoundError:
    pico_active = False
    
@app.route('/control', methods=['GET', 'POST'])
@role_required(['admin-iot','admin'])
def control():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    global pico_active
    if request.method == 'POST':
        action = request.form.get('action')
        pico_active = (action == 'on')  # True if "on", False if "off"
        # Save state to file
        with open(PICO_STATE_FILE, 'w') as f:
            f.write(str(pico_active))
    return render_template('control.html', pico_active=pico_active)


@app.route('/status')
def status():
    # Pico polls this endpoint to know whether to collect data
    return {'active': pico_active}


# === AUTOMATIC IRRIGATION DECISION ===
AUTO_PUMP_FILE = 'pump_auto.txt'
# Pump parameters
PUMP_FLOW_RATE_ML_PER_SEC = 50.0   # measured pump flow
MIN_WATER_THRESHOLD_ML = 50.0      # minimum water to actually irrigate (1 second)
TARGET_SOIL_MOISTURE = 60.0        # same default as calculate_water() target
# Previous version of auto_decision route, now replaced with compute_and_save_auto_decision()
# @app.route('/auto_decision', methods=['GET'])
# def auto_decision():
#     if not os.path.exists(file_path):
#         pump_on = False
#         pump_time = 0.0
#         water_needed = 0.0
#         result = None
#     else:
#         df = pd.read_csv(file_path)
#         if df.empty:
#             pump_on = False
#             pump_time = 0.0
#             water_needed = 0.0
#             result = None
#         else:
#             last = df.iloc[-1]
#             # Parse the timestamp string to datetime
#             dt = datetime.strptime(last['timestamp'], "%Y-%m-%d %H:%M:%S")
#             # Extract month as integer (1–12)
#             month = dt.month
#             # Call your prediction function
#             et0 = predict_from_sensor_data(
#                 temp_max=last['temperature_max'],
#                 temp_min=last['temperature_min'],
#                 pressure=last['pressure'],
#                 humidity=last['humidity'],
#                 month=month
#             )
#             kc = 0.45 # early season for this experiment
#             pot_surface = 176.7  # cm²
#             pot_volume = 1400  # ml
#             soil_m = last['soil_moisture']
#             # water_needed in mL using your function
#             water_needed = calculate_water(et0, kc, pot_surface, pot_volume, soil_m)
#             # Decide whether to irrigate and compute pump_time
#             # Only irrigate if water_needed >= MIN_WATER_THRESHOLD and soil is below target moisture
#             if water_needed >= MIN_WATER_THRESHOLD_ML and soil_m < TARGET_SOIL_MOISTURE:
#                 pump_on = True
#                 pump_time = round(water_needed / PUMP_FLOW_RATE_ML_PER_SEC, 2)  # seconds (float)
#             else:
#                 pump_on = False
#                 pump_time = 0.0
#             # Persist decision in a simple text file for Pico (format: True,2.4)
#             try:
#                 with open(AUTO_PUMP_FILE, 'w') as f:
#                     f.write(f"{pump_on},{pump_time}")
#             except Exception as e:
#                 # don't crash UI if writing fails
#                 print("Erreur AUTO_PUMP_FILE:", e)
#             result = {
#                 "ET0": et0,
#                 "Kc": kc,
#                 "ETc": et0 * kc,
#                 "Soil Moisture": soil_m,
#                 "Water Needed (ml)": water_needed,
#                 "pump_on": pump_on
#             }
#     # If Pico (MicroPython) requests JSON, return JSON response removed due to jsonify issues replaced with file comment 
#     # if request.method == 'POST' or request.headers.get('Content-Type') == 'application/json':
#     #     return result or {}, 200
#     # Otherwise, render HTML for browser
#     return render_template('auto_decision.html', result=result)


AUTO_HISTORY_FILE = 'data/auto_history.csv'
def compute_and_save_auto_decision():
    """
    Read latest sensor row, compute ET0, water_needed, pump_on and pump_time,
    write pump_auto.txt as "True,2.34" or "False,0.0" atomically.
    Return the result dict (so routes can use it).
    """
    result = None
    try:
        if not os.path.exists(file_path):
            # no sensor data yet
            pump_on = False
            pump_time = 0.0
            water_needed = 0.0
            result = None
        else:
            df = pd.read_csv(file_path)
            if df.empty:
                pump_on = False
                pump_time = 0.0
                water_needed = 0.0
                result = None
            else:
                last = df.iloc[-1]
                # parse timestamp month for predictors if needed
                dt = datetime.strptime(last['timestamp'], "%Y-%m-%d %H:%M:%S")
                month = dt.month

                et0 = predict_from_sensor_data(
                    temp_max=last['temperature_max'],
                    temp_min=last['temperature_min'],
                    pressure=last['pressure'],
                    humidity=last['humidity'],
                    month=month
                )
                # Crop Coefficient (Kc) values for different growth stages of tomatoes  
                # __________________________________________________           
                # |Phase Durée (jours)   |   Kc  |   FAO indicative  |
                # |______________________|_______|___________________|
                # |Initial               |   30  |   ~0,45           |
                # |Développement         |   40  |   entre 0,7–0,8   |
                # |Milieu                |   45  |   ~1,15           |
                # |Fin                   |   30  |   ~0,85           |
                # |______________________|_______|___________________|
                kc = 0.45 # early season for this experiment may change per crop stage
                pot_surface = 176.7  # cm² 
                pot_volume = 1400  # ml 
                soil_m = float(last['soil_moisture'])
                water_needed = calculate_water(et0, kc, pot_surface, pot_volume, soil_m)
                # Decide whether to irrigate and compute pump_time
                if water_needed >= MIN_WATER_THRESHOLD_ML and soil_m < TARGET_SOIL_MOISTURE:
                    pump_on = True
                    pump_time = round(water_needed / PUMP_FLOW_RATE_ML_PER_SEC, 2)
                else:
                    pump_on = False
                    pump_time = 0.0
                result = {
                    "timestamp": last['timestamp'],
                    "temperature": last['temperature'],
                    "temperature_min": last['temperature_min'],
                    "temperature_max": last['temperature_max'],
                    "humidity": last['humidity'],
                    "pressure": last['pressure'],
                    "soil_moisture": soil_m,
                    "ET0": et0,
                    "Kc": kc,
                    "ETc": et0 * kc,
                    "WaterNeeded": water_needed,
                    "pump_on": pump_on,
                    "pump_time": pump_time
                }
        # Append to history file
        try:
            header = [
                "timestamp","temperature","temperature_min","temperature_max",
                "humidity","pressure","soil_moisture",
                "ET0","Kc","ETc","WaterNeeded","pump_on","pump_time"
            ]
            row = [
                last['timestamp'], last['temperature'], last['temperature_min'],
                last['temperature_max'], last['humidity'], last['pressure'],
                soil_m, et0, kc, et0*kc, water_needed, pump_on, pump_time
            ]
            file_exists = os.path.exists(AUTO_HISTORY_FILE)
            with open(AUTO_HISTORY_FILE, 'a') as f:
                if not file_exists:
                    f.write(",".join(header) + "\n")
                f.write(",".join(map(str, row)) + "\n")
        except Exception as e:
            print("Erreur AUTO_HISTORY_FILE:", e)
        # write to AUTO_PUMP_FILE atomically (tmp -> replace)
        try:
            tmp = AUTO_PUMP_FILE + '.tmp'
            with open(tmp, 'w') as f:
                # format easy for Pico: True,2.34
                f.write(f"{pump_on},{pump_time}")
            os.replace(tmp, AUTO_PUMP_FILE)
        except Exception as e:
            # do not crash app if file writing fails, just log
            print("Erreur écriture AUTO_PUMP_FILE:", e)
        return result
    except Exception as e:
        print("Erreur compute_and_save_auto_decision:", e)
        # ensure safe default file
        try:
            with open(AUTO_PUMP_FILE, 'w') as f:
                f.write("False,0.0")
        except:
            pass
        return None


@app.route('/upload', methods=['POST'])
def upload_sensor_data():
    try:
        data = request.get_json(force=True)
        required_fields = [
            'timestamp', 'temperature', 'temperature_min',
            'temperature_max', 'humidity', 'pressure', 'soil_moisture'
        ]
        if not all(field in data for field in required_fields):
            return {'error': 'Champs manquants'}, 400

        file_exists = os.path.exists(file_path)

        with open(file_path, 'a') as f:
            if not file_exists:
                f.write(','.join(required_fields) + '\n')
            f.write(','.join(str(data[field]) for field in required_fields) + '\n')

        # *** Immediately compute + save auto decision so Pico gets up-to-date file ***
        compute_and_save_auto_decision()

        return {'status': 'success'}, 200

    except Exception as e:
        return {'error': str(e)}, 500


@app.route('/auto_decision', methods=['GET'])
@role_required(['admin-iot','admin'])
def auto_decision():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    # compute and save, and also get result for rendering
    result = compute_and_save_auto_decision()
    return render_template('auto_decision.html', result=result)


@app.route('/auto-decision-history')
@role_required(['admin-iot','admin'])
def auto_decision_history():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    if not os.path.exists(AUTO_HISTORY_FILE):
        table = []
    else:
        df = pd.read_csv(AUTO_HISTORY_FILE)
        table = df.to_dict(orient='records')
    return render_template('auto_decision_history.html', table=table)


@app.route('/pump/auto_status')
def pump_auto_status():
    # Returns {"pump_on": bool, "pump_time": seconds}
    try:
        with open(AUTO_PUMP_FILE, 'r') as f:
            raw = f.read().strip()
        if not raw:
            return {"pump_on": False, "pump_time": 0.0}
        # expected format: "True,2.4" or "False,0.0"
        parts = raw.split(',', 1)
        on_str = parts[0].strip()
        time_str = parts[1].strip() if len(parts) > 1 else "0"
        pump_on = (on_str == 'True')
        try:
            pump_time = float(time_str)
        except:
            pump_time = 0.0
        return {"pump_on": pump_on, "pump_time": pump_time}
    except FileNotFoundError:
        return {"pump_on": False, "pump_time": 0.0}
    except Exception as e:
        # Return safe default and optionally an error field for debugging
        return {"pump_on": False, "pump_time": 0.0, "error": str(e)}


# === PUMP STATE HANDLING (persistent) ===
PUMP_STATE_FILE = 'pump_state.txt'
# Load pump state at startup
try:
    with open(PUMP_STATE_FILE, 'r') as f:
        pump_state = f.read().strip().upper()
except FileNotFoundError:
    pump_state = "OFF"  # default
@app.route("/pump", methods=["GET", "POST"])
@role_required(['admin-manual','admin'])
def pump_control():
    #if 'user' not in session:
#       return redirect(url_for('login'))
    global pump_state
    if request.method == "POST":
        action = request.form.get("manual_pump", "OFF").upper()
        pump_state = action
        # Save state to file
        with open(PUMP_STATE_FILE, 'w') as f:
            f.write(pump_state)
    return render_template("pump_activation.html", pump_state=pump_state)

@app.route("/pump/status")
def pump_status():
    # Pico will call this to check current manual pump state
    return {"manual_pump": pump_state}


# ========== Point d'entrée ==========

# if __name__ == '__main__':
#     app.run(debug=True)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
