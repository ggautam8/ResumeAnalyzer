from flask import Flask, render_template, request
from dotenv import load_dotenv
load_dotenv()
import os
from PyPDF2 import PdfReader
from openai import OpenAI

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=os.getenv("OPENROUTER_API_KEY")
)

def get_free_model():
    models = client.models.list()
    for m in models.data:
        # pick any free chat model
        if ":free" in m.id:
            return m.id
    return None

def analyze_resume(text):
    prompt = f"""
    Analyze this resume and STRICTLY follow this format.

    Do NOT use tables.
    Do NOT use bold (**).
    Do NOT add extra symbols.

    Format:

    SCORE: <number>/100

    STRENGTHS:
    - point 1
    - point 2

    MISSING SKILLS:
    - point 1
    - point 2

    IMPROVEMENTS:
    - point 1
    - point 2

    Resume:
    {text}
    """

    model_id = get_free_model()

    if not model_id:
        return "No free models available right now. Try again later."

    response = client.chat.completions.create(
        model=model_id,
        messages=[{"role": "user", "content": prompt}]
    )

    print("FULL RESPONSE:", response)

    if response and response.choices:
        content = response.choices[0].message.content

        if content is None:
            return "ERROR"

        return content

    return "ERROR"

app = Flask(__name__)

UPLOAD_FOLDER = 'uploads'
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload():
    file = request.files['resume']

    if file:
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], file.filename)
        file.save(filepath)

        # 🔥 Extract text from PDF
        reader = PdfReader(filepath)
        text = ""

        for page in reader.pages:
            text += page.extract_text()

        analysis = analyze_resume(text)

        analysis = analyze_resume(text)

        if analysis is None or analysis == "ERROR":
            return render_template('result.html',
                                   score="Error",
                                   strengths=["AI failed to respond"],
                                   missing=[],
                                   improvements=[])

        print("==== AI OUTPUT ====")
        print(analysis)

        lines = analysis.split("\n")

        score = ""
        strengths = []
        missing = []
        improvements = []

        current_section = None

        for line in lines:
            line = line.strip()

            if not line:
                continue

            if line.startswith("SCORE"):
                score = line.split(":")[1].strip()

            elif line.startswith("STRENGTHS"):
                current_section = "strengths"
                parts = line.split(":")[1].split("-")
                strengths.extend([p.strip() for p in parts if p.strip()])

            elif line.startswith("MISSING SKILLS"):
                current_section = "missing"
                parts = line.split(":")[1].split("-")
                missing.extend([p.strip() for p in parts if p.strip()])

            elif line.startswith("IMPROVEMENTS"):
                current_section = "improvements"
                parts = line.split(":")[1].split("-")
                improvements.extend([p.strip() for p in parts if p.strip()])

            elif line.startswith("-"):
                item = line.replace("-", "").strip()

                if current_section == "strengths":
                    strengths.append(item)

                elif current_section == "missing":
                    missing.append(item)

                elif current_section == "improvements":
                    improvements.append(item)

        return render_template(
            'result.html',
            score=score,
            strengths=strengths,
            missing=missing,
            improvements=improvements
        )
        # temporarily show extracted text

    return "No file uploaded"

if __name__ == '__main__':
    app.run(debug=True)