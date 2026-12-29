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
