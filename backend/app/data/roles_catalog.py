"""Structured skill taxonomy and career role catalog (Phase 2 rule-based engine).

This single source of truth keeps skill extraction, categorization, and job-role
matching consistent and transparent. In Phases 3–4, ChromaDB + Gemini will build
on top of this with rich text documents and semantic retrieval.
"""

from __future__ import annotations

from typing import TypedDict


class RoleDefinition(TypedDict):
    role_id: str
    role_name: str
    description: str
    required_skills: list[str]
    preferred_skills: list[str]
    education_keywords: list[str]
    experience_keywords: list[str]
    next_steps: list[str]


# Canonical skill name -> category
SKILL_CATEGORIES: dict[str, list[str]] = {
    "Programming Languages": [
        "Python",
        "JavaScript",
        "TypeScript",
        "Java",
        "C++",
        "C#",
        "SQL",
        "R",
        "Go",
        "HTML",
        "CSS",
    ],
    "Web & Backend Frameworks": [
        "FastAPI",
        "Flask",
        "Django",
        "React",
        "Node.js",
        "Express",
        "REST API",
        "GraphQL",
        "Pydantic",
        "Vite",
    ],
    "Data Science & Analytics": [
        "Pandas",
        "NumPy",
        "Excel",
        "Power BI",
        "Tableau",
        "Data Visualization",
        "Matplotlib",
        "Seaborn",
        "Statistics",
        "Probability",
        "A/B Testing",
        "ETL",
        "Data Cleaning",
        "Feature Engineering",
    ],
    "Machine Learning & AI": [
        "Scikit-learn",
        "Machine Learning",
        "Deep Learning",
        "TensorFlow",
        "PyTorch",
        "NLP",
        "Computer Vision",
        "Transformers",
        "Hugging Face",
        "Model Evaluation",
        "MLOps",
    ],
    "Generative AI & RAG": [
        "Generative AI",
        "LLM",
        "RAG",
        "Prompt Engineering",
        "Embeddings",
        "Vector Database",
        "ChromaDB",
        "LangChain",
        "Gemini API",
        "OpenAI API",
    ],
    "Databases": [
        "PostgreSQL",
        "MySQL",
        "SQLite",
        "MongoDB",
        "Redis",
    ],
    "Cloud, DevOps & Tools": [
        "Git",
        "GitHub",
        "Docker",
        "Kubernetes",
        "AWS",
        "Azure",
        "GCP",
        "Linux",
        "CI/CD",
        "Pytest",
        "Unit Testing",
        "Jupyter",
        "Streamlit",
        "Airflow",
        "Spark",
    ],
    "Soft Skills": [
        "Communication",
        "Teamwork",
        "Problem Solving",
        "Leadership",
        "Time Management",
        "Critical Thinking",
        "Collaboration",
        "Presentation",
    ],
}

# Maps lowercase aliases to canonical skill names.
SKILL_ALIASES: dict[str, str] = {
    "python3": "Python",
    "js": "JavaScript",
    "ts": "TypeScript",
    "cplusplus": "C++",
    "csharp": "C#",
    "postgres": "PostgreSQL",
    "mysql db": "MySQL",
    "mongo": "MongoDB",
    "nodejs": "Node.js",
    "node js": "Node.js",
    "reactjs": "React",
    "react.js": "React",
    "expressjs": "Express",
    "rest apis": "REST API",
    "restful api": "REST API",
    "restful apis": "REST API",
    "scikit learn": "Scikit-learn",
    "sklearn": "Scikit-learn",
    "tf": "TensorFlow",
    "natural language processing": "NLP",
    "cv": "Computer Vision",
    "huggingface": "Hugging Face",
    "gen ai": "Generative AI",
    "genai": "Generative AI",
    "llms": "LLM",
    "large language models": "LLM",
    "large language model": "LLM",
    "retrieval augmented generation": "RAG",
    "retrieval-augmented generation": "RAG",
    "vector databases": "Vector Database",
    "vector db": "Vector Database",
    "chroma": "ChromaDB",
    "chroma db": "ChromaDB",
    "google gemini": "Gemini API",
    "gemini": "Gemini API",
    "google-genai": "Gemini API",
    "openai": "OpenAI API",
    "powerbi": "Power BI",
    "data viz": "Data Visualization",
    "ab testing": "A/B Testing",
    "ci cd": "CI/CD",
    "cicd": "CI/CD",
    "amazon web services": "AWS",
    "google cloud": "GCP",
    "google cloud platform": "GCP",
    "microsoft azure": "Azure",
    "testing": "Unit Testing",
    "jupyter notebook": "Jupyter",
    "problem-solving": "Problem Solving",
    "time-management": "Time Management",
    "html5": "HTML",
    "css3": "CSS",
    "apache spark": "Spark",
    "apache airflow": "Airflow",
}

ROLE_CATALOG: list[RoleDefinition] = [
    {
        "role_id": "data_analyst",
        "role_name": "Data Analyst",
        "description": "Transforms raw data into actionable business insights using SQL, spreadsheets, Python, and visualization tools.",
        "required_skills": [
            "SQL",
            "Excel",
            "Python",
            "Pandas",
            "Data Visualization",
            "Statistics",
            "Data Cleaning",
        ],
        "preferred_skills": ["Power BI", "Tableau", "NumPy", "A/B Testing", "Communication", "Presentation"],
        "education_keywords": ["data", "statistics", "mathematics", "economics", "computer science", "analytics", "bca", "mca", "b.tech", "b.sc"],
        "experience_keywords": ["analyst", "dashboard", "report", "kpi", "insight", "excel", "sql", "bi"],
        "next_steps": [
            "Build an end-to-end dashboard project in Power BI or Tableau backed by SQL queries.",
            "Practice window functions, joins, and aggregations in PostgreSQL or MySQL.",
            "Document measurable business insights from each analysis project on GitHub.",
        ],
    },
    {
        "role_id": "python_developer",
        "role_name": "Python Developer",
        "description": "Designs, builds, tests, and maintains reliable applications, scripts, APIs, and automation tools in Python.",
        "required_skills": [
            "Python",
            "Git",
            "SQL",
            "REST API",
            "Unit Testing",
            "Problem Solving",
        ],
        "preferred_skills": ["FastAPI", "Django", "Flask", "Docker", "Linux", "Pytest", "PostgreSQL", "CI/CD"],
        "education_keywords": ["computer science", "software", "information technology", "engineering", "b.tech", "bca", "mca", "b.e"],
        "experience_keywords": ["python", "api", "script", "automation", "developer", "backend", "django", "flask", "fastapi"],
        "next_steps": [
            "Strengthen object-oriented programming, type hints, decorators, and async Python.",
            "Create a REST API project with FastAPI or Django and write automated Pytest tests.",
            "Containerize a Python app with Docker and add GitHub Actions CI.",
        ],
    },
    {
        "role_id": "data_scientist",
        "role_name": "Data Scientist",
        "description": "Applies statistics, exploratory analysis, and machine learning to solve predictive and analytical problems.",
        "required_skills": [
            "Python",
            "SQL",
            "Pandas",
            "NumPy",
            "Statistics",
            "Machine Learning",
            "Scikit-learn",
            "Data Visualization",
        ],
        "preferred_skills": ["Feature Engineering", "Probability", "A/B Testing", "Model Evaluation", "Deep Learning", "Jupyter", "Matplotlib", "Seaborn"],
        "education_keywords": ["data science", "statistics", "mathematics", "computer science", "machine learning", "physics", "engineering", "m.sc", "m.tech"],
        "experience_keywords": ["model", "prediction", "classification", "regression", "hypothesis", "experiment", "notebook", "dataset"],
        "next_steps": [
            "Build a complete ML case study covering EDA, feature engineering, cross-validation, and error analysis.",
            "Review probability distributions, hypothesis testing, and evaluation metrics (ROC-AUC, F1, RMSE).",
            "Explain business impact alongside model metrics in your project README.",
        ],
    },
    {
        "role_id": "ml_engineer",
        "role_name": "Machine Learning Engineer",
        "description": "Productionizes machine learning models through scalable training pipelines, APIs, monitoring, and MLOps.",
        "required_skills": [
            "Python",
            "Machine Learning",
            "Scikit-learn",
            "Deep Learning",
            "Git",
            "Docker",
            "SQL",
            "Model Evaluation",
        ],
        "preferred_skills": ["PyTorch", "TensorFlow", "MLOps", "FastAPI", "CI/CD", "AWS", "GCP", "Azure", "Feature Engineering", "Linux"],
        "education_keywords": ["computer science", "machine learning", "artificial intelligence", "data science", "engineering", "b.tech", "m.tech"],
        "experience_keywords": ["ml", "training", "pipeline", "deploy", "inference", "pytorch", "tensorflow", "mlops", "docker"],
        "next_steps": [
            "Package a trained Scikit-learn or PyTorch model behind a FastAPI inference service.",
            "Containerize the service with Docker and add automated tests plus CI/CD.",
            "Learn experiment tracking and model monitoring fundamentals (e.g., MLflow, drift checks).",
        ],
    },
    {
        "role_id": "ai_engineer",
        "role_name": "AI Engineer",
        "description": "Builds intelligent applications combining machine learning, NLP, LLMs, APIs, and modern software engineering.",
        "required_skills": [
            "Python",
            "Machine Learning",
            "NLP",
            "LLM",
            "REST API",
            "Git",
            "Prompt Engineering",
        ],
        "preferred_skills": ["FastAPI", "RAG", "Embeddings", "Vector Database", "PyTorch", "Transformers", "Hugging Face", "Docker", "Gemini API"],
        "education_keywords": ["artificial intelligence", "computer science", "machine learning", "data science", "software", "engineering"],
        "experience_keywords": ["ai", "llm", "nlp", "rag", "embedding", "chatbot", "gemini", "openai", "transformers"],
        "next_steps": [
            "Build and deploy a full-stack AI app combining a FastAPI backend, React UI, and an LLM API.",
            "Implement structured outputs, input validation, evaluation checks, and error handling.",
            "Study embeddings, semantic search, and retrieval evaluation metrics.",
        ],
    },
    {
        "role_id": "generative_ai_developer",
        "role_name": "Generative AI Developer",
        "description": "Specializes in LLM-powered applications, prompt engineering, RAG pipelines, embeddings, and vector databases.",
        "required_skills": [
            "Python",
            "Generative AI",
            "LLM",
            "RAG",
            "Prompt Engineering",
            "Embeddings",
            "Vector Database",
            "REST API",
        ],
        "preferred_skills": ["ChromaDB", "Gemini API", "OpenAI API", "LangChain", "FastAPI", "Hugging Face", "Transformers", "Git", "Docker"],
        "education_keywords": ["artificial intelligence", "computer science", "data science", "machine learning", "software", "engineering"],
        "experience_keywords": ["generative", "genai", "rag", "chroma", "vector", "embedding", "prompt", "gemini", "langchain", "chatbot"],
        "next_steps": [
            "Build a document Q&A system using chunking, Sentence Transformers, ChromaDB, and Gemini.",
            "Track grounding quality with source citations and explicit 'not found' handling.",
            "Learn prompt injection defenses, token limits, and API cost controls.",
        ],
    },
    {
        "role_id": "backend_developer",
        "role_name": "Backend Developer",
        "description": "Architects server-side logic, REST APIs, database schemas, authentication, testing, and deployment pipelines.",
        "required_skills": [
            "Python",
            "REST API",
            "SQL",
            "Git",
            "Docker",
            "Unit Testing",
            "PostgreSQL",
        ],
        "preferred_skills": ["FastAPI", "Django", "Flask", "Node.js", "Redis", "MongoDB", "CI/CD", "Linux", "AWS", "Pydantic"],
        "education_keywords": ["computer science", "software", "information technology", "engineering", "b.tech", "bca", "mca", "b.e"],
        "experience_keywords": ["backend", "server", "api", "database", "microservice", "docker", "fastapi", "django", "node"],
        "next_steps": [
            "Design a REST API with clean layered architecture (routes, services, schemas, tests).",
            "Practice relational database modeling, indexing, migrations, and query optimization.",
            "Learn authentication (JWT/OAuth2), rate limiting, logging, and deployment on cloud platforms.",
        ],
    },
]


def get_skill_category_map() -> dict[str, str]:
    """Return canonical skill -> category mapping."""
    mapping: dict[str, str] = {}
    for category, skills in SKILL_CATEGORIES.items():
        for skill in skills:
            mapping[skill] = category
    return mapping


def get_all_canonical_skills() -> list[str]:
    """Return all canonical skill names across categories."""
    return [skill for skills in SKILL_CATEGORIES.values() for skill in skills]


def normalize_skill(raw_skill: str) -> str:
    """Normalize a user-provided skill string to its canonical name when known."""
    cleaned = " ".join(raw_skill.strip().split())
    lowered = cleaned.lower()
    if lowered in SKILL_ALIASES:
        return SKILL_ALIASES[lowered]
    for skill in get_all_canonical_skills():
        if skill.lower() == lowered:
            return skill
    return cleaned
