# import json
# from flask import session, redirect, url_for, render_template, flash

# def login(request):
#     if request.method == 'POST':
#         username = request.form['username']
#         password = request.form['password']
#         with open('data/users.json') as f:
#             users = json.load(f)
#         if username in users and users[username] == password:
#             session['user'] = username
#             return redirect(url_for('dashboard'))
#         flash("Invalid credentials")
#     return render_template('login.html')


import json
from flask import session, redirect, url_for, render_template, flash
from werkzeug.security import check_password_hash
from utils.config import Config
from werkzeug.security import generate_password_hash, check_password_hash
import os
from utils.config import Config

def signup(request):
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            with open(Config.USERS_FILE, 'r') as f:
                users = json.load(f)
        except FileNotFoundError:
            users = []

        # Vérifier si utilisateur existe déjà
        if any(u['username'] == username for u in users):
            flash("Username already exists.")
            return render_template('signin.html')

        hashed_pw = generate_password_hash(password)
        users.append({
            "username": username,
            "password": hashed_pw,
            "role": "user",
            "active": True
        })

        with open(Config.USERS_FILE, 'w') as f:
            json.dump(users, f, indent=4)

        flash("Account created! You can now login.")
        return redirect(url_for('login'))

    return render_template('signin.html')

# def login(request):
#     if request.method == 'POST':
#         username = request.form['username']
#         password = request.form['password']
        
#         with open(Config.USERS_FILE) as f:
#             users = json.load(f)
        
#         for user in users:
#             if user['username'] == username and check_password_hash(user['password'], password):
#                 session['user'] = username
#                 session['role'] = user['role']
#                 flash(f"Welcome, {username}!")
#                 return redirect(url_for('dashboard'))
        
#         flash("Invalid credentials")
    
#     return render_template('login.html')
def login(request):
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        try:
            with open(Config.USERS_FILE, 'r') as f:
                users = json.load(f)
        except FileNotFoundError:
            users = []

        for user in users:
            if user['username'] == username and check_password_hash(user['password'], password):
                # Vérifie si l'utilisateur est actif
                if not user.get('active', True):
                    flash("Your account is deactivated. Contact admin.")
                    return render_template('login.html')

                # Connexion réussie
                session['user'] = username
                session['role'] = user['role']
                flash(f"Welcome, {username}!")
                if user['role'] == 'admin' :
                    return redirect(url_for('admin_dashboard'))
                else :
                    return redirect(url_for('dashboard'))
        
        flash("Invalid credentials.")
    
    return render_template('login.html')
