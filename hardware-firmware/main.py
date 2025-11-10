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

# === FLASK RENDER ENDPOINTS ===
SERVER_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/upload'
STATUS_URL = 'https://design-and-implementation-of-an-ai-based.onrender.com/status'

# === INIT I2C (BME280) ===
i2c = I2C(0, scl=Pin(1), sda=Pin(0))
bme = BME280(i2c=i2c)

# === INIT SONDE HUMIDITÉ (HW080) ===
soil_pin = ADC(Pin(26))

# === INIT RELAIS (pompe) ===
relay = Pin(15, Pin.OUT)

# === VARIABLES TEMP MIN/MAX ===
temp_min = None
temp_max = None

# === FONCTION WIFI ===
def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.connect(SSID, PASSWORD)
    print("Connexion au WiFi...")
    while not wlan.isconnected():
        time.sleep(1)
    print("Connecté à:", wlan.ifconfig())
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

    return {
        "temperature": round(temp, 2),
        "temperature_min": round(temp_min, 2),
        "temperature_max": round(temp_max, 2),
        "pressure": round(pres, 2),
        "humidity": round(hum, 2),
        "soil_moisture": round(soil_percent, 2),
        "timestamp": time.time()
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

# === LOGIQUE DE POMPE ===
def control_pump(soil_moisture):
    if soil_moisture < 40:
        print("Sol sec. Pompe ON.")
        relay.value(1)
        time.sleep(5)  # arroser 5 secondes
        relay.value(0)
    else:
        print("Sol humide. Pompe OFF.")
        relay.value(0)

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

# === BOUCLE PRINCIPALE ===
connect_wifi()
print("Pico prêt et connecté au WiFi")

while True:
    if pico_is_active():
        print("Pico activé: collecte des données...")
        data = read_data()
        print("Données lues:", data)

        send_to_server(data)
        control_pump(data['soil_moisture'])

        # Pause 30 min, mais vérifie régulièrement si Pico reste actif
        for _ in range(30*60):
            time.sleep(1)
            if not pico_is_active():
                print("Pico désactivé pendant la pause")
                break
    else:
        print("Pico désactivé. En attente...")
        time.sleep(10)  # Vérifier toutes les 10 secondes
