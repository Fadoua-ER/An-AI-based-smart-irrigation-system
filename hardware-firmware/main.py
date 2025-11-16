import machine
import network
import time
import urequests
import ujson
from machine import I2C, Pin, ADC
from bme280 import BME280

# === CONFIGURATION WIFI ===
SSID = 'TON_WIFI'
PASSWORD = 'TON_MDP_WIFI'


# === MY FLASK RENDER ENDPOINTS ===
SERVER_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/upload'
STATUS_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/status'
PUMP_STATUS_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/pump/status'
DECISION_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/pump/auto_status'

# === YOU CAN ALSO USE  YOUR LOCAL ENDPOINTS (IP) ===
#SERVER_URL = 'http://IP address:5000/upload'
#STATUS_URL = 'http://IP address:5000/status'
#PUMP_STATUS_URL = 'http://IP address:5000/pump/status'
#DECISION_URL = 'http://IP address:5000/pump/auto_status'

# === INIT I2C (BME280) ===
i2c = I2C(0, scl=Pin(1), sda=Pin(0))
bme = BME280(i2c=i2c)

# === INIT SONDE HUMIDITÉ (HW080) ===
soil_pin = ADC(Pin(26))

# === INIT RELAIS (pompe) ===
relay = Pin(15, Pin.OUT)
relay.value(1) 

# === VARIABLES TEMP MIN/MAX ===
temp_min = None
temp_max = None

# === FONCTION WIFI ===
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    print("Connexion au WiFi...")
    while wlan.isconnected() == False:
        print("Connecting, please wait...")
        time.sleep(1)
    print("Connected! IP = ", wlan.ifconfig()[0])
    return wlan

# === LIRE LES DONNÉES ===
def read_data():
    global temp_min, temp_max
    temp, pres, hum = bme.read_compensated_data()
    temp = temp / 100
    pres = pres / 25600
    hum = hum / 1024
    # MAJ min/max température
    if temp_min is None or temp < temp_min:
        temp_min = temp
    if temp_max is None or temp > temp_max:
        temp_max = temp
    # Lecture humidité du sol
    soil_value = soil_pin.read_u16()
    soil_percent = 100 - ((soil_value / 65535) * 100)
    # Get current local time
    t = time.localtime()
    # Format timestamp like Flask: "2025-07-17 17:59:03"
    timestamp = "{:04d}-{:02d}-{:02d} {:02d}:{:02d}:{:02d}".format(
        t[0], t[1], t[2], t[3], t[4], t[5]
    )
    return {
        "temperature": round(temp, 2),
        "temperature_min": round(temp_min, 2),
        "temperature_max": round(temp_max, 2),
        "pressure": round(pres, 2),
        "humidity": round(hum, 2),
        "soil_moisture": round(soil_percent, 2),
        "timestamp": timestamp
    }

# === ENVOI AU SERVEUR FLASK ===
def send_to_server(data):
    headers = {'Content-Type': 'application/json'}
    try:
        response = urequests.post(SERVER_URL, headers=headers, data=ujson.dumps(data))
        print("Upload status:", response.status_code)
        response.close()
    except Exception as e:
        print("Erreur upload:", e)

# === LOGIQUE AUTO (ET0) ===
def auto_control_pump():
    try:
        response = urequests.get(DECISION_URL)
        data = response.json()
        response.close()
        pump_on = data.get("pump_on", False)
        pump_time = float(data.get("pump_time", 0) or 0)
        print(pump_on,pump_time)
        if pump_on and pump_time > 0:
            print("Auto → irrigation nécessaire → Pompe ON for", pump_time, "s")
            # Run pump for pump_time seconds (use ticks to allow for fractional seconds)
            relay.value(0)  # ON (active-low assumed)
            # use ticks to avoid blocking too coarsely
            target_ms = int(pump_time * 1000)
            start = time.ticks_ms()
            while time.ticks_diff(time.ticks_ms(), start) < target_ms:
                # small sleep to yield; do NOT re-check manual override here to avoid conflicts
                time.sleep(0.1)
            relay.value(1)  # OFF
            print("Auto → irrigation finished")
        else:
            print("Auto → pas d'irrigation → Pompe OFF")
            relay.value(1)
    except Exception as e:
        print("Erreur auto_decision:", e)
        relay.value(1)  # fail-safe OFF


# === VERIFIER SI PICO DOIT ETRE ACTIF ===
def pico_is_active():
    try:
        response = urequests.get(STATUS_URL)
        active = response.json().get('active', False)
        response.close()
        return active
    except Exception as e:
        print("Erreur en récupérant l'état pico:", e)
        return False

# === VERIFIER ETAT MANUEL DE LA POMPE ===
def manual_control_pump():
    try:
        response = urequests.get(PUMP_STATUS_URL)  # JSON only
        manual_pump = response.json().get('manual_pump', 'OFF')
        response.close()

        if manual_pump == "ON":
            print("MANUEL → Pompe ON forcée")
            relay.value(0)
            return True  # manual override active
        else:
            relay.value(1)
            return False
    except Exception as e:
        print("Erreur état manuel:", e)
        return False

# === BOUCLE PRINCIPALE ===
connect_wifi()
print("Pico prêt et connecté au WiFi")

while True:
    manual_on = manual_control_pump()  # always read manual state

    pico_active = pico_is_active()

    if pico_active:
        print("Pico activé: collecte des données...")
        data = read_data()
        send_to_server(data)

        if not manual_on:
            auto_control_pump()
    else:
        print("Pico désactivé")

    # Mini pause with continuous manual check
    for _ in range(10):
        time.sleep(1)
        manual_on = manual_control_pump()  # keep manual override live

        # If Pico becomes active, break pause to collect data
        if pico_is_active():
            break

