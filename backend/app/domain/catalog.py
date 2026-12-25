"""The words people choose from. The frontend reads these from `/api/catalog`, so they live once."""

LEVELS = ("Beginner", "Intermediate", "Expert")

STATUSES = ("Student", "Recent graduate", "Moving into IT", "Working in IT", "Between jobs")

# How good a finished project is, best last. A reviewer decides.
RANKS = ("Working", "Solid", "Outstanding")

ROLES = (
    "Frontend",
    "Backend",
    "Full stack",
    "Mobile",
    "Data",
    "AI / ML",
    "DevOps",
    "Testing",
    "UI / UX design",
    "Embedded",
    "Product",
)

TOPICS = (
    "AI",
    "Education",
    "Health",
    "Finance",
    "Farming",
    "Food",
    "Transport",
    "Shopping",
    "Community",
    "Developer tools",
    "Games",
    "Climate",
)

LANGUAGES = (
    "English",
    "Hindi",
    "Telugu",
    "Tamil",
    "Kannada",
    "Malayalam",
    "Marathi",
    "Bengali",
    "Gujarati",
    "Punjabi",
    "Odia",
    "Urdu",
)

SKILLS = (
    "HTML and CSS",
    "JavaScript",
    "TypeScript",
    "React",
    "Angular",
    "Vue",
    "Node.js",
    "Python",
    "Django",
    "FastAPI",
    "Java",
    "Spring Boot",
    "C#",
    ".NET",
    "C++",
    "Go",
    "PHP",
    "Ruby",
    "Rust",
    "SQL",
    "PostgreSQL",
    "MongoDB",
    "Kotlin",
    "Swift",
    "Flutter",
    "React Native",
    "Data analysis",
    "Machine learning",
    "Deep learning",
    "Generative AI",
    "Docker",
    "Kubernetes",
    "AWS",
    "Azure",
    "Google Cloud",
    "Test automation",
    "Figma",
    "Arduino",
    "Raspberry Pi",
    "Product planning",
)

# What GitHub calls a repository's main language, and the skill it shows.
GITHUB_LANGUAGES = {
    "HTML": "HTML and CSS",
    "CSS": "HTML and CSS",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "Vue": "Vue",
    "Python": "Python",
    "Jupyter Notebook": "Data analysis",
    "Java": "Java",
    "C#": "C#",
    "C++": "C++",
    "Go": "Go",
    "PHP": "PHP",
    "Ruby": "Ruby",
    "Rust": "Rust",
    "Kotlin": "Kotlin",
    "Swift": "Swift",
    "Dart": "Flutter",
    "Dockerfile": "Docker",
}

DAY_NAMES = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


def name_days(days: list[int]) -> str:
    return ", ".join(DAY_NAMES[day] for day in sorted(days))
