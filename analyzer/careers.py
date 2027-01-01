import re
from .job_matcher import names

# These are illustrative preparation profiles, not labor-market statistics.
ROLES = [
 ("Software Engineer","Build and maintain reliable applications.","Java|Git|SQL|Algorithms|Unit Testing","Issue tracker with automated tests"),
 ("Python Developer","Automate workflows and build services.","Python|Flask|SQL|Git|Pytest","Expense import API"),
 ("Machine Learning Engineer","Train and serve predictive models.","Python|Machine Learning|Scikit-learn|Docker|NumPy","Demand forecast service"),
 ("AI Engineer","Integrate AI components into applications.","Python|Artificial Intelligence|PyTorch|FastAPI|Docker","Document tagging service"),
 ("Computer Vision Engineer","Develop image analysis systems.","Python|OpenCV|Computer Vision|PyTorch|NumPy","Inventory image counter"),
 ("Data Scientist","Design experiments and evaluate models.","Python|Pandas|SQL|Scikit-learn|Matplotlib","Customer retention study"),
 ("Data Analyst","Explain trends and prepare decision reports.","SQL|Excel|Power BI|Pandas|Tableau","Retail performance dashboard"),
 ("Full Stack Developer","Connect user interfaces to databases and services.","React|JavaScript|Node.js|SQL|REST APIs","Team scheduling app"),
 ("Frontend Developer","Build accessible browser experiences.","HTML|CSS|JavaScript|React|TypeScript","Accessible product catalog"),
 ("Backend Developer","Implement APIs and persistent storage.","SQL|REST APIs|Docker|Git|PostgreSQL","Event booking API"),
 ("Android Developer","Build and test Android applications.","Kotlin|Android Studio|Android|Firebase|Jetpack Compose","Offline habit tracker"),
 ("Cloud Engineer","Run services on cloud infrastructure.","AWS|Linux|Docker|Terraform|Network Security","Repeatable staging environment"),
 ("DevOps Engineer","Automate delivery and operations.","Docker|Linux|Kubernetes|CI/CD|Terraform","Test and release pipeline"),
 ("Cybersecurity Analyst","Review events and improve defenses.","Cybersecurity|Linux|Network Security|Wireshark|Python","Synthetic alert triage dashboard"),
 ("Database Developer","Model data and optimize queries.","SQL|PostgreSQL|MySQL|Data Structures|Git","Library inventory schema"),
 ("Business Analyst","Translate business requirements into measurable outcomes.","Excel|SQL|Power BI|Agile|Jira","Requirements and KPI workbook"),
 ("QA Engineer","Verify quality and prevent regressions.","Selenium|Pytest|Postman|Jira|Unit Testing","Regression suite for a demo store"),
 ("Data Engineer","Design and maintain data pipelines.","SQL|Python|Spark|AWS|Docker","Daily data quality pipeline"),
 ("NLP Engineer","Analyze text with language models.","Python|NLP|Transformers|PyTorch|Machine Learning","Support ticket classifier"),
 ("Generative AI Engineer","Build and evaluate language model features.","Python|LLMs|LangChain|RAG|Generative AI","Grounded FAQ evaluation set"),
]


def rank(text):
    have = names(text)
    ranked = []
    for title,description,profile,project in ROLES:
        target = profile.split("|")
        matched = [s for s in target if s in have]
        ranked.append(dict(title=title, description=description, project=project,
                           matched=matched, missing=[s for s in target if s not in have],
                           score=round(100*len(matched)/len(target))))
    return sorted(ranked,key=lambda r:-r["score"])


# Each entry describes core requirements followed by supporting skills.
# Alternatives within a group earn credit once.
PROFILES = {
    "Software Engineer": ("Python/Java/C++/C#/JavaScript/Go|Data Structures|Algorithms", "Git|SQL|Unit Testing"),
    "Python Developer": ("Python|Flask/Django/FastAPI|SQL", "Git|Pytest/Unit Testing"),
    "Machine Learning Engineer": ("Python|Machine Learning/Deep Learning|Scikit-learn/PyTorch/TensorFlow/Keras", "NumPy|Pandas|Docker"),
    "AI Engineer": ("Python|Artificial Intelligence/Deep Learning/LLMs|PyTorch/TensorFlow/Keras/Transformers", "FastAPI/Flask|Docker"),
    "Computer Vision Engineer": ("OpenCV/YOLO|Computer Vision/Image Processing/Object Detection/CNN|Python/C++", "PyTorch/TensorFlow/Keras|NumPy"),
    "Data Scientist": ("Python|Machine Learning/Scikit-learn/Regression|Pandas/NumPy", "SQL|Matplotlib/Seaborn"),
    "Data Analyst": ("SQL|Excel/Pandas|Power BI/Tableau/Matplotlib", "Python|Data Analysis"),
    "Full Stack Developer": ("React/Angular/Vue.js|Node.js/Django/Flask/Spring Boot/FastAPI|SQL/MongoDB/Firebase/SQLite/PostgreSQL/MySQL", "JavaScript/TypeScript|REST APIs/GraphQL|Git"),
    "Frontend Developer": ("HTML|CSS|JavaScript/TypeScript", "React/Angular/Vue.js|Git|Tailwind CSS/Bootstrap"),
    "Backend Developer": ("REST APIs/GraphQL|Node.js/Django/Flask/Spring Boot/FastAPI|SQL/PostgreSQL/MySQL/MongoDB/SQLite", "Docker|Git|Unit Testing"),
    "Android Developer": ("Android|Kotlin/Java|Jetpack Compose", "Firebase|Git"),
    "Cloud Engineer": ("AWS/Azure/GCP|Linux|Terraform/Ansible", "Docker|Network Security"),
    "DevOps Engineer": ("CI/CD|Docker|Linux", "Kubernetes|Terraform/Ansible|AWS/Azure/GCP"),
    "Cybersecurity Analyst": ("Cybersecurity/Network Security|Wireshark/SIEM|Linux", "Python/Bash|OWASP"),
    "Database Developer": ("SQL|PostgreSQL/MySQL/SQL Server/Oracle/SQLite|Database Design", "Git|Data Structures"),
    "Business Analyst": ("Requirements Analysis|Excel|SQL/Power BI/Tableau", "Agile/Scrum|Jira"),
    "QA Engineer": ("Selenium/Pytest/Unit Testing|Test Cases|Postman/REST APIs", "Jira|Git"),
    "Data Engineer": ("SQL|ETL/Spark|Python/Scala", "AWS/Azure/GCP|Docker"),
    "NLP Engineer": ("NLP|Python|Transformers/PyTorch/TensorFlow", "Machine Learning|LLMs"),
    "Generative AI Engineer": ("LLMs/Generative AI|Python|RAG/LangChain/Transformers", "FastAPI|PyTorch/TensorFlow"),
}


# General-purpose languages alone do not establish a specialty.
SPECIALTIES = {
    "NLP Engineer": {"NLP","LLMs","Transformers"},
    "Generative AI Engineer": {"Generative AI","LLMs","RAG","LangChain","Transformers"},
    "Computer Vision Engineer": {"OpenCV","Computer Vision","Image Processing","Object Detection","CNN","YOLO"},
    "Android Developer": {"Android","Android Studio","Jetpack Compose"},
    "Cloud Engineer": {"AWS","Azure","GCP"},
    "Data Engineer": {"ETL","Spark"},
    "Cybersecurity Analyst": {"Cybersecurity","Network Security","SIEM","Wireshark","OWASP"},
    "Machine Learning Engineer": {"Machine Learning","Deep Learning","Scikit-learn","PyTorch","TensorFlow","Keras"},
    "AI Engineer": {"Artificial Intelligence","Deep Learning","LLMs","Transformers","PyTorch","TensorFlow","Keras"},
    "Python Developer": {"Python"},
}


# Separate practical evidence from the broader profile keyword score.
ML_CHECKS = [
    ("Data preparation", r"preprocessing|feature engineering|data cleaning|imputation",
     "Prepare a training dataset and document how you handle missing values and leakage."),
    ("Model training", r"(?:trained|fine.tuned|fitted).{0,90}(?:model|classifier|network|scikit|tensorflow|pytorch|mobilenet)",
     "Train a baseline and compare it with a second model on the same dataset."),
    ("Model evaluation", r"cross.validation|confusion matrix|f1.score|roc.auc|precision and recall|(?:accuracy|recall|precision).{0,18}\d+(?:\.\d+)?%",
     "Evaluate a held-out test set. Report precision, recall and F1 alongside a confusion matrix."),
    ("SQL queries", r"sql queries|sql joins|wrote.{0,25}sql|select .{1,45} from |group by|window functions",
     "Use joins and GROUP BY to summarize prediction history by class and date."),
    ("Model serving", r"model serving|(?:deployed|served|hosted).{0,70}(?:model|inference|classifier)|prediction endpoint|inference api",
     "Expose a trained model through a prediction endpoint and test invalid inputs."),
    ("Docker packaging", r"(?:dockerized|containerized|dockerfile|docker image)",
     "Package the prediction service with Docker and run it in a clean environment."),
    ("Model monitoring", r"(?:data|model|prediction|concept) drift|model monitoring|monitor(?:ed|ing).{0,35}model performance",
     "Track prediction errors and check whether the input distribution changes over time."),
]


def skill_plan(title, text, have, groups):
    strengths, steps = [], []
    if title == "Machine Learning Engineer":
        for label, pattern, action in ML_CHECKS:
            line = next((s.strip().lstrip("¢•* ").strip() for s in text.splitlines()
                         if re.search(pattern, s, re.I) and not re.search(
                             r"\b(?:no experience|never|plan to|learning to|not yet)\b", s, re.I)), None)
            if line:
                strengths.append((label, line[:240]))
            else:
                if label == "SQL queries" and "SQLite" in have:
                    action = "SQLite is listed. " + action
                if label == "Model serving" and "Flask" in have:
                    action = "Build on your Flask experience. " + action
                steps.append((label, action))
    for group in groups:
        if group["found"] or (title == "Machine Learning Engineer" and group["required"] == "Docker"):
            continue
        steps.append((group["required"], group["partial"] or
                      "Practice this in the project below and describe what you built."))
    return dict(strengths=strengths, steps=steps)


def role_matches(text):
    from .job_matcher import resume_evidence
    have, evidence, related = resume_evidence(text)

    def assess(profile):
        groups = []
        for group in profile.split("|"):
            choices = group.split("/") if group != "CI/CD" else ["CI/CD", "GitHub Actions", "Jenkins"]
            found = [s for s in choices if s in have]
            partial = next((related[s] for s in choices if s in related), "") if not found else ""
            groups.append(dict(required=" or ".join(choices), found=", ".join(found),
                               partial=partial, credit=1 if found else .5 if partial else 0,
                               evidence=list(dict.fromkeys(evidence[s] for s in found if s in evidence))))
        return groups

    ranked = []
    for title, description, _, project in ROLES:
        if title in SPECIALTIES and not have.intersection(SPECIALTIES[title]):
            continue
        core, supporting = map(assess, PROFILES[title])
        matched = [g["found"] for g in core if g["found"]]
        if len(matched) < 2:
            continue
        score = round(sum(weight * sum(g["credit"] for g in groups)/len(groups)
                          for weight, groups in [(80, core), (20, supporting)]))
        ranked.append(dict(title=title, description=description, project=project,
                           matched=matched, core=core, supporting=supporting,
                           plan=skill_plan(title, text, have, core+supporting),
                           score=score, count=len(core)))
    return sorted(ranked, key=lambda r: (-r["score"], r["title"]))[:8]
