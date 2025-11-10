import os
from dotenv import load_dotenv

# Charger les variables d'environnement du fichier .env
load_dotenv()

class Config:
    # Clé secrète pour les sessions Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'fallback_secret_key')

    # Configuration email (Flask-Mail)
    MAIL_SERVER = 'smtp.gmail.com'
    MAIL_PORT = 587
    MAIL_USE_TLS = True
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    # MAIL_DEFAULT_SENDER = os.getenv('MAIL_USERNAME')  

    # Chemins vers les fichiers de données
    USERS_FILE = os.path.join('data', 'users.json')
    HISTORY_FILE = os.path.join('data', 'history.csv')
    DEMO_REQUESTS_FILE = os.path.join('data', 'demo_requests.json')

    # Modèle IA à charger
    MODEL_PATH = os.path.join('models', 'model.pkl')
