import re

GROUPS = {
    "Programming languages": "Python|Java|C++|C#|C|JavaScript|TypeScript|Kotlin|Go=Golang|Rust|PHP|Ruby|Swift|Scala|MATLAB|Dart|Perl|Bash",
    "Web development": "HTML=HTML5|CSS=CSS3|React=React.js=ReactJS=React JS|Node.js=NodeJS=Node JS|Flask|Django|FastAPI|Angular|Vue.js=VueJS|Express.js=ExpressJS|Next.js=NextJS|Tailwind CSS=Tailwind|Bootstrap|REST APIs=REST API=RESTful APIs=RESTful API|GraphQL|Spring Boot",
    "Artificial intelligence": "Artificial Intelligence=AI|Generative AI=GenAI|NLP=Natural Language Processing|LLMs=LLM=Large Language Models|LangChain|Transformers|RAG",
    "Machine learning": "Machine Learning=ML|Scikit-learn=sklearn=scikit learn|XGBoost|Random Forest|Regression|Clustering|LightGBM",
    "Deep learning": "Deep Learning|TensorFlow|PyTorch|Keras|Neural Networks=Neural Network|CNN|LSTM",
    "Computer vision": "Computer Vision|OpenCV=cv2|YOLO|Object Detection|Image Processing|OCR",
    "Data science": "Data Science|Pandas|NumPy|SciPy|Matplotlib|Seaborn|Power BI=PowerBI|Tableau|Excel|Spark=PySpark|Data Analysis",
    "Databases": "SQL|MySQL|MongoDB|Firebase|PostgreSQL=Postgres|SQLite|Redis|Oracle|NoSQL|SQL Server",
    "Cloud computing": "AWS=Amazon Web Services|Azure|GCP=Google Cloud=Google Cloud Platform|EC2|S3|Lambda",
    "DevOps": "Docker|GitHub Actions|Jenkins|Terraform|Kubernetes=K8s|Linux|CI/CD=CI CD=CICD=Continuous Integration|Ansible",
    "Mobile development": "Android Studio|Android|iOS|Flutter|React Native|Jetpack Compose",
    "Cybersecurity": "Cybersecurity=Cyber Security|Network Security|Wireshark|Cryptography|Penetration Testing|OWASP",
    "Software engineering": "Agile|Scrum|OOP=Object Oriented Programming|Data Structures|Algorithms|Unit Testing=Unit Tests=Unit Test|Microservices|System Design|Selenium|Pytest",
    "Development tools": "Git|GitHub|GitLab|VS Code=Visual Studio Code|Jira|Postman|Figma|Jupyter|IntelliJ",
    "Professional skills": "Requirements Analysis=Requirements Gathering=Business Requirements|Test Cases=Test Case Design|Database Design=Data Modeling=Data Modelling|ETL=Data Pipelines|SIEM",
}


def _index():
    """Compile once, grouping candidates by the first complete word."""
    index = {}
    order = []
    for category, names in GROUPS.items():
        for entry in names.split("|"):
            name = entry.split("=")[0]
            order.append((category, name))
            for alias in entry.split("="):
                key = re.match(r"\w+", alias).group().lower()
                pattern = re.compile(re.escape(alias)+r"(?![\w+#])",
                                     0 if name in ("C","Go") else re.I)
                index.setdefault(key, []).append((name, pattern))
    return index, order


INDEX, ORDER = _index()
START = re.compile(r"(?<![\w+#])\w+")
CONTACT = re.compile(r"https?://\S+|[\w.+-]+@[\w.-]+|github\.com/\S+", re.I)


def _matches(text):
    if "@" in text or "/" in text:
        text = CONTACT.sub(" ", text)
    for token in START.finditer(text):
        for name, pattern in INDEX.get(token.group().lower(), ()):
            if pattern.match(text, token.start()):
                yield name


def has_skill(text):
    return next(_matches(text), None) is not None


def skills(text):
    hits = set(_matches(text))
    found = {}
    for category, name in ORDER:
        if name in hits:
            found.setdefault(category, []).append(name)
    return found
