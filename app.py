import os
import sqlite3
from groq import Groq
from dotenv import load_dotenv
from PyPDF2 import PdfReader
from flask import Flask, render_template, request

app = Flask(__name__)
load_dotenv()
saved_resume_text = ""
client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)
conn = sqlite3.connect("users.db")
cursor = conn.cursor()
UPLOAD_FOLDER = "uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT,
    email TEXT,
    password TEXT
)
""")

conn.commit()
conn.close()

# Login Page
@app.route("/", methods=["GET", "POST"])
def home():

    if request.method == "POST":

        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE email=? AND password=?",
            (email, password)
        )

        user = cursor.fetchone()

        conn.close()

        if user:
            return render_template("dashboard.html",name=user[1])
        else:
            return "Invalid Credentials"

    return render_template("index.html")

#Log-out
@app.route("/logout")
def logout():
    return render_template("index.html")

# Register Page
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        conn = sqlite3.connect("users.db")
        cursor = conn.cursor()

        cursor.execute(
            "INSERT INTO users (name,email,password) VALUES (?,?,?)",
                (name, email, password)
        )

        conn.commit()

        print("User saved successfully!")

        conn.close()

        return render_template("index.html")

    return render_template("register.html")

#resume
@app.route("/resume")
def resume():
    return render_template("resume.html")

#interview-prep
@app.route("/interview")
def interview():
    return render_template("interview.html")

#mock-interview

@app.route("/mock_interview")
def mock_interview():

    return render_template(
        "mock_interview_start.html"
    )
@app.route("/start_mock_interview", methods=["POST"])
def start_mock_interview():
    
    file = request.files["resume"]

    if not file:
        return "Please upload a resume."

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    reader = PdfReader(filepath)

    resume_text = ""

    for page in reader.pages:

        text = page.extract_text()

        if text:
            resume_text += text
        resume_lower = resume_text.lower()

        resume_keywords = [
        "education",
        "skills",
        "project",
        "experience",
        "   internship",
        "certification"
    ]

    count = 0

    for keyword in resume_keywords:

        if keyword in resume_lower:
            count += 1

    if count < 2:

        return """
    <!DOCTYPE html>
<html>
<head>

<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">

<style>

body{
    background:#f8fafc;
    font-family:Poppins,sans-serif;
}

.error-card{
    max-width:600px;
    margin:100px auto;
    background:white;
    padding:40px;
    border-radius:15px;
    box-shadow:0 4px 15px rgba(0,0,0,0.08);
    text-align:center;
}

.error-icon{
    font-size:60px;
    margin-bottom:15px;
}

h2{
    color:#dc2626;
    font-weight:700;
}

p{
    color:#6b7280;
}

</style>

</head>

<body>

<div class="error-card">

    <div class="error-icon">
        ⚠️
    </div>

    <h2>Invalid Resume Detected</h2>

    <p>
        The uploaded document does not appear to be a resume.
        Please upload a valid resume PDF containing sections such as
        Skills, Education, Projects, Experience, or Certifications.
    </p>

    <a href="/interview" class="btn btn-primary mt-3">
        Upload Another Resume
    </a>

</div>

</body>
</html>
"""


    prompt = f"""
Generate 5 interview questions based on this resume.

Focus on:
- Projects
- Skills
- Internships
- Certifications
- Technical Knowledge

Return HTML only.

Resume:

{resume_text}
"""

    chat_completion = client.chat.completions.create(

        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],

        model="llama-3.3-70b-versatile"

    )

    questions = (
        chat_completion
        .choices[0]
        .message
        .content
    )
    if not questions.strip():

        questions = """
    <h4>Question 1</h4>
    <p>Tell me about yourself.</p>

    <h4>Question 2</h4>
    <p>Explain your strongest project.</p>

    <h4>Question 3</h4>
    <p>What are your strengths?</p>

    <h4>Question 4</h4>
    <p>Why should we hire you?</p>

    <h4>Question 5</h4>
    <p>Where do you see yourself in 5 years?</p>
    """

    return render_template(
        "mock_questions.html",
        questions=questions
    )
   
#mock-feedback 
@app.route("/mock_feedback", methods=["POST"])
def mock_feedback():
    answer1 = request.form["answer1"]
    answer2 = request.form["answer2"]
    answer3 = request.form["answer3"]
    answer4 = request.form["answer4"]
    answer5 = request.form["answer5"]

    questions = request.form["questions"]
    prompt = f"""
You are a senior software engineering interviewer.

Interview Questions:

{questions}

Candidate Answers:

Q1 Answer:
{answer1}

Q2 Answer:
{answer2}

Q3 Answer:
{answer3}

Q4 Answer:
{answer4}

Q5 Answer:
{answer5}

For EACH answer:

1. Check if the answer actually addresses the question.
2. Give a score out of 10.
3. Mention missing points.
4. Mention technical mistakes.
5. Suggest an improved answer.

If the answer is empty, give 0/10.

Be strict.

Return HTML only.

Use this structure:

<h2>Overall Interview Score</h2>

<p>Score: X/10</p>

<h2>Question 1 Feedback</h2>

<ul>
<li>Score</li>
<li>Strengths</li>
<li>Weaknesses</li>
<li>Improved Answer</li>
</ul>

Repeat for all 5 questions.

Then provide:

<h2>Overall Strengths</h2>

<ul>
<li>...</li>
</ul>

<h2>Areas For Improvement</h2>

<ul>
<li>...</li>
</ul>
"""


    

    

    try:

        chat_completion = client.chat.completions.create(

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            model="llama-3.3-70b-versatile"

        )

        feedback = (
            chat_completion
            .choices[0]
            .message
            .content
        )

    except Exception as e:

        print(e)

        feedback = "Feedback could not be generated."

    return render_template(
        "mock_result.html",
        feedback=feedback
    )

#aptitude
@app.route("/aptitude")
def aptitude():
    return render_template("aptitude.html")

@app.route("/generate_aptitude", methods=["POST"])
def generate_aptitude():

    topic = request.form["topic"]

    prompt = f"""
Generate 5 aptitude questions.

Topic: {topic}

Return ONLY valid HTML.

Use EXACTLY this format:

<h3>Question 1</h3>
<p>Question text</p>
<ul>
<li>A. Option</li>
<li>B. Option</li>
<li>C. Option</li>
<li>D. Option</li>
</ul>

<h3>Question 2</h3>
<p>Question text</p>
<ul>
<li>A. Option</li>
<li>B. Option</li>
<li>C. Option</li>
<li>D. Option</li>
</ul>

<h3>Question 3</h3>
<p>Question text</p>
<ul>
<li>A. Option</li>
<li>B. Option</li>
<li>C. Option</li>
<li>D. Option</li>
</ul>

<h3>Question 4</h3>
<p>Question text</p>
<ul>
<li>A. Option</li>
<li>B. Option</li>
<li>C. Option</li>
<li>D. Option</li>
</ul>

<h3>Question 5</h3>
<p>Question text</p>
<ul>
<li>A. Option</li>
<li>B. Option</li>
<li>C. Option</li>
<li>D. Option</li>
</ul>

<div id="answer-section">

<h3>Answers</h3>

<ul>
<li>1. A</li>
<li>2. B</li>
<li>3. C</li>
<li>4. D</li>
<li>5. A</li>

</ul>

</div>

Do not use markdown.
Do not use code blocks.
"""


    try:

        chat_completion = client.chat.completions.create(

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            model="llama-3.3-70b-versatile"

        )

        aptitude_question = (
            chat_completion
            .choices[0]
            .message
            .content
        )

    except Exception as e:

        aptitude_question = f"""
        Error:

        {e}
        """

    return render_template(
        "aptitude_result.html",
        aptitude_question=aptitude_question
    )

#generate questions
@app.route("/generate_questions", methods=["POST"])
def generate_questions():

    file = request.files["resume"]

    if not file:
        return "Please upload a resume."

    filepath = os.path.join(
        app.config["UPLOAD_FOLDER"],
        file.filename
    )

    file.save(filepath)

    reader = PdfReader(filepath)

    resume_text = ""

    for page in reader.pages:
    
        text = page.extract_text()

        if text:
            resume_text += text
    resume_lower = resume_text.lower()

    resume_keywords = [
        "education",
        "skills",
        "project",
        "experience",
        "internship",
        "certification"
    ]

    count = 0

    for keyword in resume_keywords:

        if keyword in resume_lower:
            count += 1

    if count < 2:
        return """
<!DOCTYPE html>
<html>
<head>

<link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">

<style>

body{
    background:#f8fafc;
    font-family:Poppins,sans-serif;
}

.error-card{
    max-width:600px;
    margin:100px auto;
    background:white;
    padding:40px;
    border-radius:15px;
    box-shadow:0 4px 15px rgba(0,0,0,0.08);
    text-align:center;
}

.error-icon{
    font-size:60px;
    margin-bottom:15px;
}

h2{
    color:#dc2626;
    font-weight:700;
}

p{
    color:#6b7280;
}

</style>

</head>

<body>

<div class="error-card">

    <div class="error-icon">
        ⚠️
    </div>

    <h2>Invalid Resume Detected</h2>

    <p>
        The uploaded document does not appear to be a resume.
        Please upload a valid resume PDF containing sections such as
        Skills, Education, Projects, Experience, or Certifications.
    </p>

    <a href="/interview" class="btn btn-primary mt-3">
        Upload Another Resume
    </a>

</div>

</body>
</html>
"""

        
    prompt = f"""
        You are a professional technical interviewer.

        Based on this resume generate:

        1. 5 HR Questions
        2. 5 Technical Questions
        3. 5 Project-Based Questions

        The questions must be based on:

        - Skills
        - Projects
        - Internships
        - Certifications
        Return HTML only.

               

        Example:

        <h3>HR Questions</h3>
        <ul>
        <li>Question</li>
        </ul>

        <h3>Technical Questions</h3>
        <ul>
        <li>Question</li>
        </ul>

        <h3>Project Questions</h3>
        <ul>
        <li>Question</li>
        </ul>

        Resume:

        {resume_text}
        """
    try:

        chat_completion = client.chat.completions.create(

            messages=[
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            model="llama-3.3-70b-versatile"

        )

        questions = (
            chat_completion
            .choices[0]
            .message
            .content
        )

    except Exception as e:

        print(e)

        questions = "Questions could not be generated."
    return render_template(
        "questions.html",
        questions=questions
    )
                

#upload
@app.route("/upload_resume", methods=["POST"])
def upload_resume():

    file = request.files["resume"]

    if file:

        filepath = os.path.join(
            app.config["UPLOAD_FOLDER"],
            file.filename
        )

        file.save(filepath)

        reader = PdfReader(filepath)

        resume_text = ""

        for page in reader.pages:
            text = page.extract_text()

            if text:
                resume_text += text
        resume_lower = resume_text.lower()

        resume_keywords = [
            "education",
            "skills",
            "project",
            "experience",
            "internship",
            "certification"
        ]

        count = 0

        for keyword in resume_keywords:

            if keyword in resume_lower:
                count += 1
        if count < 2:

            return render_template(
                "invalid_resume.html"
            )
        global saved_resume_text
        saved_resume_text = resume_text

        prompt = f"""
You are an ATS Resume Analyzer.

Analyze the resume and return ONLY HTML.

Use EXACTLY this structure:

<div class="card p-3 mb-3 border-success">
<h3>ATS Score</h3>
<p>Score out of 100</p>
</div>

<div class="card p-3 mb-3">
<h3>Summary</h3>
<p>Summary here</p>
</div>

<div class="card p-3 mb-3 border-success">
<h3>Strengths</h3>
<ul>
<li>Point</li>
<li>Point</li>
<li>Point</li>
</ul>
</div>

<div class="card p-3 mb-3 border-danger">
<h3>Weaknesses</h3>
<ul>
<li>Point</li>
<li>Point</li>
<li>Point</li>
</ul>
</div>

<div class="card p-3 mb-3 border-primary">
<h3>Suggestions</h3>
<ul>
<li>Point</li>
<li>Point</li>
<li>Point</li>
</ul>
</div>

Do not use markdown.
Do not use code blocks.
Do not change this format.

Resume:

{resume_text}
"""

        try:

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                model="llama-3.3-70b-versatile"
            )

            ai_feedback = (
                chat_completion
                .choices[0]
                .message
                .content
            )

        except Exception as e:

            print(e)

            ai_feedback = """
AI Feedback could not be generated.

Please check:
- Groq API Key
- Internet Connection
- API Limits
"""

        return render_template(
            "resume_result.html",
            ai_feedback=ai_feedback,
            resume_text=resume_text,
            score=100
        )

    return "No File Selected"








if __name__ == "__main__":
    app.run(debug=True, port=8000)