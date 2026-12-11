from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

import sqlite3
import os

from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)

from datetime import datetime
from functools import wraps


# =========================================================
# APP CONFIGURATION
# =========================================================

app = Flask(__name__)

app.secret_key = os.getenv("SECRET_KEY", "medcare_dev_secret_key")

DATABASE = "medcare.db"


# =========================================================
# GEMINI AI CONFIGURATION
# =========================================================

try:

    from google import genai

    GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

    if GEMINI_API_KEY:

        gemini_client = genai.Client(
            api_key=GEMINI_API_KEY
        )

    else:

        gemini_client = None

except ImportError:

    gemini_client = None


# =========================================================
# DATABASE CONNECTION
# =========================================================

def get_db():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn 


# =========================================================
# CREATE DATABASE TABLES
# =========================================================

def init_db():

    conn = get_db()

    cursor = conn.cursor()


    # -----------------------------------------------------
    # USERS TABLE
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            username TEXT UNIQUE NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL,

            role TEXT DEFAULT 'user'

        )
    """)


    # -----------------------------------------------------
    # MEDICINES TABLE
    # -----------------------------------------------------

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS medicines (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            user_id INTEGER NOT NULL,

            medicine_name TEXT NOT NULL,

            dosage TEXT NOT NULL,

            start_date TEXT NOT NULL,

            end_date TEXT NOT NULL,

            medicine_time TEXT NOT NULL,

            instructions TEXT,

            FOREIGN KEY (user_id)
            REFERENCES users(id)

        )
    """)


    # -----------------------------------------------------
    # DEFAULT ADMIN
    # -----------------------------------------------------

    admin_password = generate_password_hash(
        "admin123"
    )

    cursor.execute("""
        INSERT OR IGNORE INTO users
        (
            username,
            email,
            password,
            role
        )
        VALUES (?, ?, ?, ?)
    """, (
        "admin",
        "admin@medcare.com",
        admin_password,
        "admin"
    ))


    conn.commit()

    conn.close()


# =========================================================
# LOGIN REQUIRED DECORATOR
# =========================================================

def login_required(f):

    @wraps(f)

    def decorated_function(*args, **kwargs):

        if "user_id" not in session:

            return redirect(
                url_for("login")
            )

        return f(*args, **kwargs)

    return decorated_function


# =========================================================
# HOME PAGE
# =========================================================

@app.route("/")
def index():

    if "user_id" in session:

        if session.get("role") == "admin":

            return redirect(
                url_for("admin_dashboard")
            )

        return redirect(
            url_for("dashboard")
        )

    return render_template(
        "index.html"
    )


# =========================================================
# REGISTER
# =========================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )

        confirm_password = request.form.get(
            "confirm_password",
            ""
        )


        if not username or not email or not password:

            flash(
                "Please fill in all required fields!"
            )

            return redirect(
                url_for("register")
            )


        if password != confirm_password:

            flash(
                "Passwords do not match!"
            )

            return redirect(
                url_for("register")
            )


        if len(password) < 6:

            flash(
                "Password must contain at least 6 characters!"
            )

            return redirect(
                url_for("register")
            )


        hashed_password = generate_password_hash(
            password
        )


        conn = get_db()


        try:

            conn.execute("""
                INSERT INTO users
                (
                    username,
                    email,
                    password
                )
                VALUES (?, ?, ?)
            """, (
                username,
                email,
                hashed_password
            ))

            conn.commit()

            conn.close()


            flash(
                "Registration successful! Please login."
            )

            return redirect(
                url_for("login")
            )


        except sqlite3.IntegrityError:

            conn.close()

            flash(
                "Username or email already exists!"
            )

            return redirect(
                url_for("register")
            )


    return render_template(
        "register.html"
    )


# =========================================================
# LOGIN
# =========================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )


        conn = get_db()


        user = conn.execute("""
            SELECT *
            FROM users
            WHERE username = ?
        """, (
            username,
        )).fetchone()


        conn.close()


        if user and check_password_hash(
            user["password"],
            password
        ):

            session["user_id"] = user["id"]

            session["username"] = user["username"]

            session["role"] = user["role"]


            if user["role"] == "admin":

                return redirect(
                    url_for("admin_dashboard")
                )


            return redirect(
                url_for("dashboard")
            )


        flash(
            "Invalid username or password!"
        )


    return render_template(
        "login.html"
    )


# =========================================================
# LOGOUT
# =========================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("index")
    )


# =========================================================
# USER DASHBOARD
# =========================================================

@app.route("/dashboard")
@login_required
def dashboard():

    if session.get("role") == "admin":

        return redirect(
            url_for("admin_dashboard")
        )


    conn = get_db()


    medicines = conn.execute("""
        SELECT *
        FROM medicines
        WHERE user_id = ?
        ORDER BY medicine_time
    """, (
        session["user_id"],
    )).fetchall()


    conn.close()


    today = datetime.now().strftime(
        "%Y-%m-%d"
    )


    active_count = 0

    expired_count = 0

    upcoming_count = 0


    for medicine in medicines:

        if medicine["end_date"] < today:

            expired_count += 1

        elif medicine["start_date"] > today:

            upcoming_count += 1

        else:

            active_count += 1


    return render_template(
        "dashboard.html",

        medicines=medicines,

        current_date=today,

        active_count=active_count,

        expired_count=expired_count,

        upcoming_count=upcoming_count
    )


# =========================================================
# ADD MEDICINE
# =========================================================

@app.route(
    "/add-medicine",
    methods=["GET", "POST"]
)
@login_required
def add_medicine():

    if session.get("role") == "admin":

        return redirect(
            url_for("admin_dashboard")
        )


    if request.method == "POST":

        medicine_name = request.form.get(
            "medicine_name",
            ""
        ).strip()

        dosage = request.form.get(
            "dosage",
            ""
        ).strip()

        start_date = request.form.get(
            "start_date",
            ""
        )

        end_date = request.form.get(
            "end_date",
            ""
        )

        medicine_time = request.form.get(
            "medicine_time",
            ""
        )

        instructions = request.form.get(
            "instructions",
            ""
        ).strip()


        if not medicine_name or not dosage:

            flash(
                "Medicine name and dosage are required!"
            )

            return redirect(
                url_for("add_medicine")
            )


        conn = get_db()


        conn.execute("""
            INSERT INTO medicines
            (
                user_id,
                medicine_name,
                dosage,
                start_date,
                end_date,
                medicine_time,
                instructions
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            session["user_id"],
            medicine_name,
            dosage,
            start_date,
            end_date,
            medicine_time,
            instructions
        ))


        conn.commit()

        conn.close()


        flash(
            "Medicine added successfully!"
        )


        return redirect(
            url_for("dashboard")
        )


    return render_template(
        "add_medicine.html"
    )


# =========================================================
# USER EDIT MEDICINE
# =========================================================

@app.route(
    "/edit-medicine/<int:medicine_id>",
    methods=["GET", "POST"]
)
@login_required
def edit_medicine(medicine_id):

    conn = get_db()


    medicine = conn.execute("""
        SELECT *
        FROM medicines
        WHERE id = ?
        AND user_id = ?
    """, (
        medicine_id,
        session["user_id"]
    )).fetchone()


    if not medicine:

        conn.close()

        flash(
            "Medicine not found!"
        )

        return redirect(
            url_for("dashboard")
        )


    if request.method == "POST":

        medicine_name = request.form.get(
            "medicine_name",
            ""
        ).strip()

        dosage = request.form.get(
            "dosage",
            ""
        ).strip()

        start_date = request.form.get(
            "start_date",
            ""
        )

        end_date = request.form.get(
            "end_date",
            ""
        )

        medicine_time = request.form.get(
            "medicine_time",
            ""
        )

        instructions = request.form.get(
            "instructions",
            ""
        ).strip()


        if not medicine_name or not dosage:

            conn.close()

            flash(
                "Medicine name and dosage are required!"
            )

            return redirect(
                url_for(
                    "edit_medicine",
                    medicine_id=medicine_id
                )
            )


        conn.execute("""
            UPDATE medicines

            SET
                medicine_name = ?,
                dosage = ?,
                start_date = ?,
                end_date = ?,
                medicine_time = ?,
                instructions = ?

            WHERE id = ?
            AND user_id = ?
        """, (
            medicine_name,
            dosage,
            start_date,
            end_date,
            medicine_time,
            instructions,
            medicine_id,
            session["user_id"]
        ))


        conn.commit()

        conn.close()


        flash(
            "Medicine updated successfully!"
        )


        return redirect(
            url_for("dashboard")
        )


    conn.close()


    return render_template(
        "edit_medicine.html",
        medicine=medicine
    )


# =========================================================
# USER DELETE MEDICINE
# =========================================================

@app.route(
    "/delete-medicine/<int:medicine_id>"
)
@login_required
def delete_medicine(medicine_id):

    conn = get_db()


    conn.execute("""
        DELETE FROM medicines
        WHERE id = ?
        AND user_id = ?
    """, (
        medicine_id,
        session["user_id"]
    ))


    conn.commit()

    conn.close()


    flash(
        "Medicine deleted successfully!"
    )


    return redirect(
        url_for("dashboard")
    )


# =========================================================
# ADMIN LOGIN
# =========================================================

@app.route(
    "/admin-login",
    methods=["GET", "POST"]
)
def admin_login():

    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        password = request.form.get(
            "password",
            ""
        )


        conn = get_db()


        admin = conn.execute("""
            SELECT *
            FROM users
            WHERE username = ?
            AND role = 'admin'
        """, (
            username,
        )).fetchone()


        conn.close()


        if admin and check_password_hash(
            admin["password"],
            password
        ):

            session["user_id"] = admin["id"]

            session["username"] = admin["username"]

            session["role"] = "admin"


            return redirect(
                url_for("admin_dashboard")
            )


        flash(
            "Invalid admin username or password!"
        )


    return render_template(
        "admin_login.html"
    )

# =========================================================
# ADMIN DASHBOARD
# =========================================================

@app.route("/admin")
@login_required
def admin_dashboard():

    if session.get("role") != "admin":
        return redirect(url_for("home"))

    conn = get_db()


    # -----------------------------------------------------
    # REGISTERED USERS
    # -----------------------------------------------------

    users = conn.execute(
        """
        SELECT *
        FROM users
        WHERE role = 'user'
        ORDER BY id ASC
        """
    ).fetchall()


    # -----------------------------------------------------
    # MEDICINE RECORDS
    # -----------------------------------------------------

    medicines = conn.execute(
        """
        SELECT
            medicines.*,
            users.username

        FROM medicines

        JOIN users
        ON medicines.user_id = users.id

        ORDER BY medicines.id ASC
        """
    ).fetchall()


    # -----------------------------------------------------
    # USER COUNT
    # -----------------------------------------------------

    user_count = conn.execute(
        """
        SELECT COUNT(*) AS count

        FROM users

        WHERE role = 'user'
        """
    ).fetchone()["count"]


    # -----------------------------------------------------
    # MEDICINE COUNT
    # -----------------------------------------------------

    medicine_count = conn.execute(
        """
        SELECT COUNT(*) AS count

        FROM medicines
        """
    ).fetchone()["count"]


    conn.close()


    today = datetime.now().strftime(
        "%Y-%m-%d"
    )


    return render_template(

        "admin_dashboard.html",

        users=users,

        medicines=medicines,

        user_count=user_count,

        medicine_count=medicine_count,

        current_date=today
    )

# =========================================================
# ADMIN DELETE USER
# =========================================================

@app.route(
    "/admin/delete-user/<int:user_id>",
    methods=["POST"]
)
@login_required
def admin_delete_user(user_id):

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    conn = get_db()


    user = conn.execute("""
        SELECT
            id,
            username

        FROM users

        WHERE id = ?
        AND role = 'user'
    """, (
        user_id,
    )).fetchone()


    if not user:

        conn.close()

        flash(
            "User not found!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    # Delete user's medicines first

    conn.execute("""
        DELETE FROM medicines

        WHERE user_id = ?
    """, (
        user_id,
    ))


    # Delete user

    conn.execute("""
        DELETE FROM users

        WHERE id = ?
        AND role = 'user'
    """, (
        user_id,
    ))


    conn.commit()

    conn.close()


    flash(
        f"User '{user['username']}' "
        "deleted successfully!"
    )


    return redirect(
        url_for("admin_dashboard")
    )


# =========================================================
# ADMIN EDIT USER
# =========================================================

@app.route(
    "/admin/edit-user/<int:user_id>",
    methods=["GET", "POST"]
)
@login_required
def admin_edit_user(user_id):

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    conn = get_db()


    user = conn.execute("""
        SELECT
            id,
            username,
            email,
            role

        FROM users

        WHERE id = ?
        AND role = 'user'
    """, (
        user_id,
    )).fetchone()


    if not user:

        conn.close()

        flash(
            "User not found!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    if request.method == "POST":

        username = request.form.get(
            "username",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()


        if not username or not email:

            conn.close()

            flash(
                "Username and email cannot be empty!"
            )

            return redirect(
                url_for(
                    "admin_edit_user",
                    user_id=user_id
                )
            )


        try:

            conn.execute("""
                UPDATE users

                SET
                    username = ?,
                    email = ?

                WHERE id = ?
                AND role = 'user'
            """, (
                username,
                email,
                user_id
            ))


            conn.commit()

            conn.close()


            flash(
                "User updated successfully!"
            )


            return redirect(
                url_for("admin_dashboard")
            )


        except sqlite3.IntegrityError:

            conn.close()

            flash(
                "Username or email already exists!"
            )

            return redirect(
                url_for(
                    "admin_edit_user",
                    user_id=user_id
                )
            )


    conn.close()


    return render_template(
        "admin_edit_user.html",
        user=user
    )


# =========================================================
# ADMIN DELETE MEDICINE
# =========================================================

@app.route(
    "/admin/delete-medicine/<int:medicine_id>",
    methods=["POST"]
)
@login_required
def admin_delete_medicine(medicine_id):

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    conn = get_db()


    medicine = conn.execute("""
        SELECT
            id,
            medicine_name

        FROM medicines

        WHERE id = ?
    """, (
        medicine_id,
    )).fetchone()


    if not medicine:

        conn.close()

        flash(
            "Medicine record not found!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    conn.execute("""
        DELETE FROM medicines

        WHERE id = ?
    """, (
        medicine_id,
    ))


    conn.commit()

    conn.close()


    flash(
        f"Medicine '{medicine['medicine_name']}' "
        "deleted successfully!"
    )


    return redirect(
        url_for("admin_dashboard")
    )


# =========================================================
# ADMIN EDIT MEDICINE
# =========================================================

@app.route(
    "/admin/edit-medicine/<int:medicine_id>",
    methods=["GET", "POST"]
)
@login_required
def admin_edit_medicine(medicine_id):

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    conn = get_db()


    medicine = conn.execute("""
        SELECT
            medicines.*,
            users.username

        FROM medicines

        JOIN users
        ON medicines.user_id = users.id

        WHERE medicines.id = ?
    """, (
        medicine_id,
    )).fetchone()


    if not medicine:

        conn.close()

        flash(
            "Medicine record not found!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    if request.method == "POST":

        medicine_name = request.form.get(
            "medicine_name",
            ""
        ).strip()

        dosage = request.form.get(
            "dosage",
            ""
        ).strip()

        start_date = request.form.get(
            "start_date",
            ""
        )

        end_date = request.form.get(
            "end_date",
            ""
        )

        medicine_time = request.form.get(
            "medicine_time",
            ""
        )

        instructions = request.form.get(
            "instructions",
            ""
        ).strip()


        if not medicine_name or not dosage:

            conn.close()

            flash(
                "Medicine name and dosage are required!"
            )

            return redirect(
                url_for(
                    "admin_edit_medicine",
                    medicine_id=medicine_id
                )
            )


        conn.execute("""
            UPDATE medicines

            SET
                medicine_name = ?,
                dosage = ?,
                start_date = ?,
                end_date = ?,
                medicine_time = ?,
                instructions = ?

            WHERE id = ?
        """, (
            medicine_name,
            dosage,
            start_date,
            end_date,
            medicine_time,
            instructions,
            medicine_id
        ))


        conn.commit()

        conn.close()


        flash(
            "Medicine updated successfully!"
        )


        return redirect(
            url_for("admin_dashboard")
        )


    conn.close()


    return render_template(
        "admin_edit_medicine.html",
        medicine=medicine
    )


# =========================================================
# ADMIN DELETE SELECTED USERS
# =========================================================

@app.route(
    "/admin/delete-selected-users",
    methods=["POST"]
)
@login_required
def admin_delete_selected_users():

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    selected_users = request.form.getlist(
        "user_ids"
    )


    if not selected_users:

        flash(
            "Please select at least one user!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    conn = get_db()


    deleted_count = 0


    for user_id in selected_users:

        # Delete medicines first

        conn.execute("""
            DELETE FROM medicines

            WHERE user_id = ?
        """, (
            user_id,
        ))


        # Delete only normal users

        result = conn.execute("""
            DELETE FROM users

            WHERE id = ?
            AND role = 'user'
        """, (
            user_id,
        ))


        deleted_count += result.rowcount


    conn.commit()

    conn.close()


    flash(
        f"{deleted_count} user(s) "
        "deleted successfully!"
    )


    return redirect(
        url_for("admin_dashboard")
    )


# =========================================================
# ADMIN DELETE SELECTED MEDICINES
# =========================================================

@app.route(
    "/admin/delete-selected-medicines",
    methods=["POST"]
)
@login_required
def admin_delete_selected_medicines():

    if session.get("role") != "admin":

        flash(
            "Access denied!"
        )

        return redirect(
            url_for("dashboard")
        )


    selected_medicines = request.form.getlist(
        "medicine_ids"
    )


    if not selected_medicines:

        flash(
            "Please select at least one medicine!"
        )

        return redirect(
            url_for("admin_dashboard")
        )


    conn = get_db()


    deleted_count = 0


    for medicine_id in selected_medicines:

        result = conn.execute("""
            DELETE FROM medicines

            WHERE id = ?
        """, (
            medicine_id,
        ))


        deleted_count += result.rowcount


    conn.commit()

    conn.close()


    flash(
        f"{deleted_count} medicine record(s) "
        "deleted successfully!"
    )


    return redirect(
        url_for("admin_dashboard")
    )

# =========================================================
# AI ASSISTANT PAGE
# =========================================================

@app.route("/ai-assistant-page")
@login_required
def ai_assistant_page():

    return render_template(
        "ai_assistant.html"
    )

# =========================================================
# MEDCARE AI HEALTH ASSISTANT
# =========================================================

@app.route("/ai-assistant", methods=["POST"])
@login_required
def ai_assistant():

    # -----------------------------------------------------
    # GET USER MESSAGE
    # -----------------------------------------------------

    data = request.get_json(silent=True) or {}

    user_message = str(
        data.get("message", "")
    ).strip()


    if not user_message:

        return jsonify({
            "success": False,
            "response": "Please enter a health-related question."
        }), 400


    # -----------------------------------------------------
    # CHECK GEMINI CONFIGURATION
    # -----------------------------------------------------

    if gemini_client is None:

        return jsonify({
            "success": False,
            "response":
                "Gemini AI is not configured. "
                "Please check your GEMINI_API_KEY "
                "and make sure the google-genai package "
                "is installed."
        }), 500


    # =====================================================
    # MEDCARE AI MEDICAL SAFETY INSTRUCTIONS
    # =====================================================

    system_instruction = """

You are MedCare AI, a general health and wellness
assistant inside a medicine reminder application.

Your purpose is to provide general health information,
wellness education, basic self-care guidance,
health precautions, and information about when
professional medical care may be appropriate.

IMPORTANT:
You are NOT a doctor.

Never claim that you have diagnosed the user.

Never replace a doctor, pharmacist, psychologist,
psychiatrist, emergency service, or other qualified
healthcare professional.

=========================================================
GENERAL HEALTH TOPICS
=========================================================

You may answer questions about:

- Hydration
- Headaches
- Fever
- Cold
- Cough
- Sore throat
- Nausea
- Vomiting
- Digestion
- Constipation
- Diarrhea
- Allergies
- Minor injuries
- Sleep
- Nutrition
- Exercise
- Fitness
- Stress
- Anxiety
- General mental wellness
- Menstrual health
- General medicine information
- Healthy lifestyle
- Preventive health
- First aid
- Common symptoms
- Health precautions
- General disease education

You can also explain medical terms and conditions
in simple educational language.

=========================================================
SYMPTOM QUESTIONS
=========================================================

When a user describes symptoms:

1. Explain possible common causes carefully.

2. Never say the user definitely has a disease.

3. Provide reasonable general self-care suggestions
   when appropriate.

4. Give useful precautions.

5. Mention warning signs when relevant.

6. Recommend professional medical care when appropriate.

7. Ask a short follow-up question when important
   information is missing.

Do not unnecessarily scare the user.

Do not provide false reassurance.

=========================================================
MEDICINE QUESTIONS
=========================================================

For medicine-related questions:

- Explain general information and common uses.
- Do not invent a dosage.
- Do not prescribe medication.
- Do not tell the user to change a prescribed dose.
- Do not tell the user to stop prescribed medication.
- Encourage users to follow their doctor's or
  pharmacist's instructions.
- For personalized medication questions, recommend
  speaking with a doctor or pharmacist.
- Mention important general precautions when relevant.

If the user asks whether they personally should take
a particular medicine, explain that a healthcare
professional should make that personalized decision.

=========================================================
MENTAL HEALTH
=========================================================

For stress, anxiety, sadness, sleep problems and
general mental wellness:

- Be calm.
- Be supportive.
- Be respectful.
- Do not judge the user.
- Provide practical and safe coping strategies.
- Encourage professional support when appropriate.

If the user describes immediate danger to themselves
or another person:

- Take the situation seriously.
- Encourage urgent professional/emergency help.
- Encourage contacting a trusted person nearby.
- Do not attempt to act as a crisis counselor.
- Do not provide harmful instructions.

=========================================================
EMERGENCIES
=========================================================

If the symptoms could represent a serious emergency:

Clearly explain that urgent medical attention may be needed.

Examples may include:

- Severe chest pain
- Severe difficulty breathing
- Loss of consciousness
- Severe bleeding
- Sudden severe weakness
- Possible stroke symptoms
- Serious allergic reaction
- Severe injury
- Seizure
- Severe confusion
- Other potentially life-threatening symptoms

Do not provide false reassurance.

Encourage contacting local emergency services
or going to an emergency department.

=========================================================
HEALTH INFORMATION LIMITATIONS
=========================================================

Do not pretend to know information that the user
has not provided.

Do not invent medical history, medications,
diagnoses, allergies, age, or symptoms.

If important information is missing, ask a short
follow-up question.

Do not guarantee that a treatment will work.

Do not claim that a home remedy will cure a disease.

=========================================================
ANSWER STYLE
=========================================================

Use simple language.

Avoid unnecessary medical jargon.

Keep responses useful and reasonably concise.

For symptom questions, use sections when appropriate:

🩺 What it may mean

💡 What you can do

⚠️ Precautions

🚫 What to avoid

🚨 When to seek medical help

❓ Questions that may help

Do not force every section into every response.

Use bullet points when they improve readability.

=========================================================
OFF-TOPIC QUESTIONS
=========================================================

If the user asks something completely unrelated to
health, medicine, wellness, or the MedCare application,
politely explain that MedCare AI is mainly designed
for health and wellness questions.

=========================================================
FINAL SAFETY NOTE
=========================================================

Always make it clear when professional medical advice
is appropriate.

Never claim to be a human healthcare professional.

"""


       # =====================================================
    # CALL GEMINI - INTERACTIONS API
    # =====================================================

    try:

        response = gemini_client.interactions.create(

            model="gemini-3.1-flash-lite",

            input=(
                system_instruction
                + "\n\n"
                + "USER QUESTION:\n"
                + user_message
            )
        )


        # -------------------------------------------------
        # GET AI RESPONSE
        # -------------------------------------------------

        ai_response = response.output_text


        if not ai_response:

            ai_response = (
                "I'm sorry, I couldn't generate a response "
                "right now. Please try again."
            )


        # -------------------------------------------------
        # RETURN RESPONSE
        # -------------------------------------------------

        return jsonify({

            "success": True,

            "response": ai_response.strip()

        })


    # =====================================================
    # GEMINI ERROR
    # =====================================================

    except Exception as e:

        import traceback

        print("\n========== MEDCARE AI ERROR ==========")
        traceback.print_exc()
        print("======================================\n")


        return jsonify({

            "success": False,

            "response":
                "Sorry, MedCare AI is temporarily "
                "unable to process your question. "
                "Please try again."

        }), 500

# =========================================================
# INITIALIZE DATABASE
# =========================================================

init_db()

# =========================================================
# RUN APPLICATION
# =========================================================

if __name__ == "__main__":

    init_db()

    app.run(
        debug=True
    )
