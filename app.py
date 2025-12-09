from flask import Flask, render_template, request, redirect, url_for, session, jsonify
import face_recognition
import os
from datetime import datetime
import csv

app = Flask(__name__)
app.secret_key = "smart_attendance_secret"

# ---------------- CONFIG ---------------- #
KNOWN_FACES_DIR = 'known_faces'
attendance_file = "attendance_report.csv"

if not os.path.exists(attendance_file):
    with open(attendance_file, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Name", "Date", "Time", "Status"])

# Load known faces
known_faces = []
known_names = []

for filename in os.listdir(KNOWN_FACES_DIR):
    if filename.lower().endswith(('.jpg', '.png', '.jpeg')):
        image = face_recognition.load_image_file(os.path.join(KNOWN_FACES_DIR, filename))
        encoding = face_recognition.face_encodings(image)
        if encoding:
            known_faces.append(encoding[0])
            known_names.append(filename.split(".")[0])

# Dummy Login
USER_CREDENTIALS = {"admin": "admin123"}

# ---------------- ROUTES ---------------- #

@app.route('/')
def login():
    return render_template('login.html')

@app.route('/login', methods=['POST'])
def do_login():
    username = request.form['username']
    password = request.form['password']

    if username in USER_CREDENTIALS and USER_CREDENTIALS[username] == password:
        session['user'] = username
        return redirect(url_for('dashboard'))

    return render_template('login.html', error="Invalid Credentials!")

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html')

@app.route('/upload', methods=['POST'])
def upload():
    if 'user' not in session:
        return jsonify({"error": "Not logged in"}), 401

    file = request.files['image']
    file_path = "uploaded.jpg"
    file.save(file_path)

    unknown_image = face_recognition.load_image_file(file_path)
    face_locations = face_recognition.face_locations(unknown_image, model="hog")
    encodings = face_recognition.face_encodings(unknown_image, face_locations)

    recognized = []
    today = datetime.now().strftime("%Y-%m-%d")
    cur_time = datetime.now().strftime("%H:%M:%S")

    for unknown_encoding in encodings:
        face_distances = face_recognition.face_distance(known_faces, unknown_encoding)
        best_match_index = face_distances.argmin()
        best_distance = face_distances[best_match_index]

        threshold = 0.48
        if best_distance < threshold:
            name = known_names[best_match_index]
            recognized.append(name)

    recognized = list(set(recognized))  # remove duplicates

    # Save Present students
    for student in recognized:
        with open(attendance_file, "a", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([student, today, cur_time, "Present"])

    # Compute Absentees
    absents = [s for s in known_names if s not in recognized]

    # Save absent students only once per day
    if absents:
        for student in absents:
            with open(attendance_file, "a", newline="") as f:
                writer = csv.writer(f)
                writer.writerow([student, today, "-", "Absent"])

    if len(recognized) == 0:
        return jsonify({"recognized": [], "absent": absents, "message": "No face recognized!"})

    return jsonify({"recognized": recognized, "absent": absents, "message": "Attendance Updated!"})

@app.route('/report')
def report():
    if 'user' not in session:
        return redirect(url_for('login'))

    today = datetime.now().strftime("%Y-%m-%d")
    report_data = []

    if os.path.exists(attendance_file):
        with open(attendance_file, "r") as f:
            reader = csv.reader(f)
            next(reader)  # skip header
            for row in reader:
                if row[1] == today:
                    report_data.append(row)

    return render_template("report.html", report=report_data)

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

# ---------------- RUN APP ---------------- #
if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5000, debug=True)
