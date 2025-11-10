# from flask_mail import Mail, Message

# def setup_mail(app):
#     app.config['MAIL_SERVER'] = 'smtp.gmail.com'
#     app.config['MAIL_PORT'] = 587
#     app.config['MAIL_USE_TLS'] = True
#     app.config['MAIL_USERNAME'] = 'your_email@gmail.com'
#     app.config['MAIL_PASSWORD'] = 'your_app_password'

#     return Mail(app)

# mail = None

# def handle_contact_form(form):
#     global mail
#     msg = Message(subject="Demo Request from Smart Irrigation",
#                   sender=form['email'],
#                   recipients=["your_email@gmail.com"],
#                   body=f"Name: {form['name']}\nMessage:\n{form['message']}")
#     mail.send(msg)


# from flask_mail import Message
# from config import Config

# mail = None

# def init_mail(m):  # On injecte l'objet mail de Flask
#     global mail
#     mail = m

# def handle_contact_form(form):
#     msg = Message(
#         subject="Demo Request | Smart Irrigation System",
#         sender=form['email'],
#         recipients=[Config.MAIL_USERNAME],
#         body=f"Name: {form['name']}\nEmail: {form['email']}\nMessage:\n{form['message']}"
#     )
#     mail.send(msg)

import json
from datetime import datetime
from flask_mail import Message
from utils.config import Config

mail = None

def init_mail(m):
    global mail
    mail = m

def handle_contact_form(form):
    msg = Message(
        subject="Demo Request | Smart Irrigation System",
        sender=form['email'],
        recipients=[Config.MAIL_USERNAME],
        reply_to=form['email'],
        body=f"Name: {form['name']}\nEmail: {form['email']}\nMessage:\n{form['message']}"
    )
    mail.send(msg)

    # Sauvegarde en local dans demo_requests.json
    try:
        with open(Config.DEMO_REQUESTS_FILE, 'r') as f:
            requests = json.load(f)
    except FileNotFoundError:
        requests = []

    requests.append({
        "name": form['name'],
        "email": form['email'],
        "message": form['message'],
        "date": datetime.now().strftime("%Y-%m-%d %H:%M")
    })

    with open(Config.DEMO_REQUESTS_FILE, 'w') as f:
        json.dump(requests, f, indent=4)
