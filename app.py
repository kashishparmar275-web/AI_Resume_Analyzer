from flask import Flask , render_template ,  request , session, redirect, url_for
import sqlite3
from werkzeug.security import generate_password_hash, check_password_hash
from docx import Document
from werkzeug.utils import secure_filename
import os
from PyPDF2 import PdfReader
from job_matching import match_job_roles
import json
import uuid
from dotenv import load_dotenv
load_dotenv()
def create_database():
    conn = sqlite3.connect('users.db')

    conn.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    ''')
    conn.execute('''
    CREATE TABLE IF NOT EXISTS resume_history (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        filename TEXT NOT NULL,
        extracted_skills TEXT,
        job_results TEXT,
        total_characters INTEGER,
        analyzed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    )
''')

    conn.commit()
    conn.close()


app = Flask(__name__ , template_folder='templates')

print("Templates folder:", os.path.abspath("templates"))
print("Upload file exists:", os.path.exists("templates/upload.html"))
print("Files:", os.listdir("templates"))

app.config['UPLOAD_FOLDER'] = 'uploads'
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
app.config['MAX_CONTENT_LENGTH'] = 5 * 1024 * 1024

app.secret_key = os.environ.get("SECRET_KEY")

def extract_docx_text(file_path):

    doc = Document(file_path)

    text = ""

    for paragraph in doc.paragraphs:
        text += paragraph.text + "\n"

    return text

def extract_pdf_text(file_path):

    reader = PdfReader(file_path)

    text = ""

    for page in reader.pages:
        text += page.extract_text() or ""

    return text
  # Skills Database

skills_list = [
    # Technical Skills
    "Python", "SQL", "Excel", "Advanced Excel", "Power BI",
    "Pandas", "NumPy", "Machine Learning", "Deep Learning",
    "HTML", "CSS", "JavaScript", "Flask", "Data Analysis",
    "Data Visualization", "Statistics", "MySQL", "Tableau",
    "Data Cleaning", "KPI Reporting", "Problem Solving",

    # HR Skills
    "Human Resource Management", "Recruitment", "Recruitment Coordination",
    "Talent Acquisition", "Employee Records", "Employee Management",
    "Attendance Management", "Payroll Management", "Payroll Processing",
    "HR Documentation", "HR Operations", "HRIS",
    "Interview Scheduling", "Interview Coordination",
    "Onboarding", "Employee Onboarding", "Training and Development",
    "Performance Management", "Resume Screening",
    "Candidate Screening", "Candidate Sourcing",
    "Labour Laws", "Employee Engagement",

    # Marketing Skills
    "Digital Marketing", "Social Media Marketing", "SEO", "SEM",
    "Content Marketing", "Email Marketing", "Market Research",
    "Brand Management", "Campaign Management", "Google Analytics",

    # Sales Skills
    "Sales", "Lead Generation", "Customer Relationship Management",
    "CRM", "Negotiation", "Client Management",
    "Business Development", "Sales Reporting",

    # Finance and Accounting Skills
    "Accounting", "Financial Analysis", "Financial Reporting",
    "Bookkeeping", "Budgeting", "Taxation",
    "Accounts Payable", "Accounts Receivable",
    "Tally", "GST", "Auditing",

    # Administration and Customer Service
    "Administration", "Office Management", "Documentation",
    "Data Entry", "Record Management", "Customer Service",
    "Customer Support", "Communication", "Time Management",
    "Teamwork", "Leadership", "Attention to Detail",
    "Organizational Skills", "Presentation Skills"
]


# Skill Extraction Function
def extract_skills(resume_text):

    found_skills = []

    resume_text = resume_text.lower()

    for skill in skills_list:
        if skill.lower() in resume_text:
            found_skills.append(skill)

    return found_skills



@app.route('/') 
def home(): 
    return render_template('index.html')

@app.route('/login', methods=['GET','POST'])
def login():

    if request.method == 'POST':

        email= request.form['email']
        password= request.form['password']

        conn = sqlite3.connect('users.db')
        conn.row_factory = sqlite3.Row

        try:
            user = conn.execute('select * from users where email = ?',
                                (email,)).fetchone()
            if user and check_password_hash(user['password'],password):
                session['user_id'] = user['id']
                session['user_name'] = user['name']
                return redirect(url_for('dashboard'))
            else:
                return render_template(
                    'login.html',
                    error="Invalid email or password. Please try again."
                    )
        finally:
            conn.close()
    return render_template('login.html')


@app.route('/dashboard')
def dashboard():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row

    total_resumes = conn.execute(
        'SELECT COUNT(*) FROM resume_history WHERE user_id = ?',
        (session['user_id'],)
    ).fetchone()[0]

    latest_resume = conn.execute(
        '''SELECT * FROM resume_history
           WHERE user_id = ?
           ORDER BY analyzed_at DESC LIMIT 1''',
        (session['user_id'],)
    ).fetchone()

    conn.close()

    total_skills = 0
    best_match = 0
    top_job = "No recommendation available"

    if latest_resume:
        skills = latest_resume['extracted_skills'].split(',')
        total_skills = len([s for s in skills if s.strip()])

        job_results = json.loads(latest_resume['job_results'] or '[]')

        if job_results:
            best_match = job_results[0]['Match Percentage']
            top_job = job_results[0]['Job Role']

    return render_template(
        'dashboard.html',
        name=session['user_name'],
        total_resumes=total_resumes,
        total_skills=total_skills,
        best_match=best_match,
        top_job=top_job
    )


@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']

        hashed_password = generate_password_hash(password)

        conn = sqlite3.connect('users.db')

        try:
            conn.execute(
                'INSERT INTO users (name, email, password) VALUES (?, ?, ?)',
                (name, email, hashed_password)
            )
            conn.commit()
            return redirect(url_for('login'))

        except sqlite3.IntegrityError:
            return render_template(
                'register.html',
                error="Email already registered. Please login."
            )

        finally:
            conn.close()

    return render_template('register.html')

@app.route('/upload', methods=['GET', 'POST'])
def upload_resume():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    if request.method == 'POST':

        if 'resume' not in request.files:
            return "No file selected"

        file = request.files['resume']

        if file.filename == '':
            return "Please select a file"

        if not file.filename.lower().endswith(('.pdf', '.docx')):
            return "Only PDF and DOCX files are allowed"
        
       
        filename = secure_filename(file.filename)
        file_extension = os.path.splitext(filename)[1]
        saved_filename = f"{uuid.uuid4().hex}{file_extension}"
        file_path = os.path.join(
            app.config['UPLOAD_FOLDER'], saved_filename
            )

        file.save(file_path)
        if os.path.getsize(file_path) == 0:
            os.remove(file_path)
            return "Selected file is empty. Please upload a valid resume."
    
        
        try:
            if saved_filename.lower().endswith('.pdf'):
                resume_text = extract_pdf_text(file_path)
            else:
                resume_text = extract_docx_text(file_path)
        except Exception as e:
            os.remove(file_path)
            return "Invalid or corrupted resume file. Please upload a valid PDF or DOCX."

        if not resume_text.strip():
            os.remove(file_path)
            return "Resume contains no readable text. Please upload another resume."
        found_skills = extract_skills(resume_text)
        job_matches = match_job_roles(found_skills)
        conn = sqlite3.connect('users.db')
        conn.execute('''
        INSERT INTO resume_history
        (user_id, filename, extracted_skills, job_results, total_characters)
        VALUES (?, ?, ?, ?, ?)
        ''', (
            session['user_id'],
            filename,
            ', '.join(found_skills),\
                json.dumps(job_matches),
                len(resume_text)
                ))
        conn.commit()
        conn.close()
        return render_template(
            'result.html',
          total_characters=len(resume_text),
          found_skills=found_skills,
          job_matches=job_matches[:5]
         )

        
    return render_template('upload.html')

@app.route('/history')
def resume_history():

    if 'user_id' not in session:
        return redirect(url_for('login'))

    conn = sqlite3.connect('users.db')
    conn.row_factory = sqlite3.Row

    history = conn.execute(
        'SELECT * FROM resume_history WHERE user_id = ? ORDER BY analyzed_at DESC',
        (session['user_id'],)
    ).fetchall()

    conn.close()

    history_data = []

    for item in history:
        history_data.append({
            'filename': item['filename'],
            'analyzed_at': item['analyzed_at'],
            'total_characters': item['total_characters'],
            'extracted_skills': item['extracted_skills'],
            'job_results': json.loads(item['job_results'] or '[]')
        })

    return render_template('history.html', history=history_data)



@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))





create_database()



if __name__ == '__main__':
    app.run(debug=True)