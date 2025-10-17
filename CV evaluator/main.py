import os
import json
from google import genai
from config import API_KEY  


genai.configure(api_key=API_KEY)


JD_PATH = "sample_inputs/jd.txt"
CV_DIR = "sample_inputs"
OUTPUT_DIR = "output_files"
PROMPT_TEMPLATE = "prompt.md"  

os.makedirs(OUTPUT_DIR, exist_ok=True)

def read_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except FileNotFoundError:
        print(f" File is not found: {path}")
        return ""

def prepare_prompt(jd_text, cv_text):
    template = read_file(PROMPT_TEMPLATE)
    prompt = template.replace("{{JOB_DESCRIPTION}}", jd_text)
    prompt = prompt.replace("{{CANDIDATE_CV}}", cv_text)
    return prompt

def generate_report(data, cv_name):
    md = f"""# {cv_name} — CV vērtējums

**Atbilstības rezultāts:** {data['match_score']}%  
**Secinājums:** {data['verdict']}

### Kopsavilkums
{data['summary']}

### Stiprās puses
- """ + "\n- ".join(data['strengths']) + """

### Trūkstošās prasības
- """ + "\n- ".join(data['missing_requirements']) + """
"""
    return md

def call_gemini_flash(prompt):
    model = genai.GenerativeModel("gemini-2.5-flash")
    response = model.generate_content(
        prompt,
        generation_config={"temperature": 0.3}
    )
    try:
        return json.loads(response.text)
    except json.JSONDecodeError:
        print(" Gemini neatgrieza derīgu JSON. Teksts saglabāts kā raw_output.txt")
        with open(os.path.join(OUTPUT_DIR, "raw_output.txt"), "w", encoding="utf-8") as f:
            f.write(response.text)
        return None

def main():
    jd_text = read_file(JD_PATH)
    if not jd_text:
        print(" Darba apraksts nav atrasts.")
        return

    cv_files = [f for f in os.listdir(CV_DIR) if f.startswith("cv") and f.endswith(".txt")]
    if not cv_files:
        print(" CV faili nav atrasti.")
        return

    for cv_file in cv_files:
        print(f" Apstrādā: {cv_file}")
        cv_text = read_file(os.path.join(CV_DIR, cv_file))
        if not cv_text:
            print(f" CV nav atrasts: {cv_file}")
            continue
        prompt = prepare_prompt(jd_text, cv_text)

        result = call_gemini_flash(prompt)
        if not result:
            continue

        json_path = os.path.join(OUTPUT_DIR, cv_file.replace(".txt", ".json"))
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        report_md = generate_report(result, cv_file.replace(".txt", ""))
        report_path = os.path.join(OUTPUT_DIR, cv_file.replace(".txt", "_report.md"))
        with open(report_path, "w", encoding="utf-8") as f:
            f.write(report_md)

        print(f" Saglabāts: {json_path}")

    print("\n Gatavs! Visi rezultāti ir mapē output_files/")

if __name__ == "__main__":
    main()
