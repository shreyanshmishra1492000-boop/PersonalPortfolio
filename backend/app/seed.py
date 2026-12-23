
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.project import Project
from app.models.skill import Skill


PROJECTS = [
    {
        "name": "CampusBite",
        "slug": "campusbite",
        "description": "A full-stack food ordering application connecting customer orders with restaurant and menu management.",
        "status": "Portfolio project",
        "categories": ["Full-stack"],
        "technology_tags": ["Python", "FastAPI", "PostgreSQL", "JWT"],
        "features": [
            "Authentication and role-based authorization",
            "Restaurant and menu management",
            "Order workflows",
            "Simulated payment transactions",
        ],
        "problem": "A food ordering experience has to connect customer ordering with restaurant operations, menu data, and a clear order lifecycle.",
        "solution": "CampusBite brings restaurant and menu management together with customer ordering and simulated payment transactions.",
        "architecture": "The high-level product flow connects customer and restaurant interfaces to application services and persistent data. Authorization separates role-specific operations, while order and simulated payment workflows remain explicit.",
        "challenges": [
            "Keeping restaurant management, menu updates, and customer ordering coherent across roles.",
            "Representing order progression clearly without treating simulated payments as real transactions.",
        ],
        "image_url": "/assets/images/projects/campusbite.webp",
        "github_url": None,
        "live_demo_url": "https://campus-bite-backend-sigma.vercel.app/",
        "display_order": 1,
    },
    {
        "name": "SeatDesk",
        "slug": "seatdesk",
        "description": "A deployed intercity bus booking and operations platform built around live seat inventory and reliable trip workflows.",
        "status": "Deployed",
        "categories": ["Full-stack", "Booking"],
        "technology_tags": ["Python", "FastAPI", "PostgreSQL", "JWT"],
        "features": [
            "Real-time seat inventory and 15-minute seat holds",
            "Concurrency management and role-based access",
            "Cancellation refunds and transaction auditing",
            "Natural-language trip search",
        ],
        "problem": "Intercity booking needs to prevent conflicting seat selections while giving passengers and operators a clear view of trip availability.",
        "solution": "SeatDesk combines real-time seat inventory with timed holds, role-based operations, cancellation refunds, and natural-language trip search.",
        "architecture": "The high-level flow links trip search to seat inventory, timed holds, booking and cancellation workflows, and transaction audit records.",
        "challenges": [
            "Managing concurrent requests against shared seat inventory.",
            "Coordinating 15-minute holds with booking completion and cancellation refunds.",
            "Keeping operational actions and transaction history auditable.",
        ],
        "image_url": "/assets/images/projects/seatdesk.webp",
        "github_url": None,
        "live_demo_url": "https://seat-desk-pi.vercel.app/",
        "display_order": 2,
    },
    {
        "name": "EvalLedger",
        "slug": "evalledger",
        "description": "An LLM evaluation and cost regression platform for inspecting usage, reviewing test cases, and comparing models.",
        "status": "Portfolio project",
        "categories": ["Generative AI"],
        "technology_tags": [
            "Python",
            "OpenAI API",
            "LLM evaluation",
            "Cost analysis",
        ],
        "features": [
            "Token usage analysis and cost estimation",
            "Test-case evaluation and interactive reviews",
            "Success-rate graphs",
            "Comparisons between AI models",
        ],
        "problem": "Model evaluation needs a way to connect test-case outcomes with token usage and estimated cost so regressions and model differences are easier to inspect.",
        "solution": "EvalLedger brings evaluation results, usage analysis, cost estimation, interactive review, and model comparisons into one workflow.",
        "architecture": "The high-level flow moves from model and test-case inputs to evaluation results, token and cost analysis, then to review and comparison views.",
        "challenges": [
            "Making model results comparable across test cases without obscuring individual outcomes.",
            "Presenting token usage and estimated cost alongside success-rate trends.",
            "Supporting human review as part of the evaluation workflow.",
        ],
        "image_url": "/assets/images/projects/evalledger.webp",
        "github_url": None,
        "live_demo_url": "https://eval-ledger.vercel.app/",
        "display_order": 3,
    },
]


SKILLS = [
    ("Python", "Backend", "A foundation for backend services and application logic."),
    ("FastAPI", "Backend", "A Python framework for building HTTP APIs."),
    ("REST APIs", "Backend", "Resource-oriented interfaces for client and service communication."),
    ("HTML", "Frontend", "Semantic structure for accessible web experiences."),
    ("CSS", "Frontend", "Responsive layouts, reusable styles, and interface polish."),
    ("Vanilla JavaScript", "Frontend", "Native browser behavior without an application framework."),
    ("PostgreSQL", "Database", "Relational data storage for application workflows."),
    ("SQLAlchemy", "Database", "Python ORM patterns for working with relational data."),
    ("Supabase", "Database", "Hosted PostgreSQL platform for application data."),
    ("JWT", "Security", "Token-based authentication workflows."),
    ("Authentication", "Security", "Identity and sign-in flows for application users."),
    ("Authorization", "Security", "Role-aware access to application capabilities."),
    ("OpenAI API", "Generative AI", "An API option for integrating generative AI capabilities."),
    ("LLM integration", "Generative AI", "Connecting language models with product workflows."),
    ("LLM evaluation", "Generative AI", "Evaluating model responses against test cases and criteria."),
    ("Git", "Developer tools", "Version control for tracking and collaborating on code."),
    ("GitHub", "Developer tools", "Repository hosting and collaboration workflows."),
    ("VS Code", "Developer tools", "A code editor for everyday development work."),
    ("Bruno", "Developer tools", "A desktop tool for working with API requests."),
    ("Postman", "Developer tools", "A platform for building and testing API requests."),
    ("Swagger", "Developer tools", "OpenAPI documentation and interactive API exploration."),
]


def seed_database(db: Session) -> None:

    # Insert new projects or update existing live URLs.
    for order, project_data in enumerate(PROJECTS, start=1):
        project_data["display_order"] = order

        existing = db.scalar(
            select(Project).where(
                Project.slug == project_data["slug"]
            )
        )

        if existing is None:
            db.add(Project(**project_data))
        else:
            existing.live_demo_url = project_data["live_demo_url"]
            existing.image_url = project_data["image_url"]

    # Insert skills without creating duplicate records.
    for order, (name, category, description) in enumerate(
        SKILLS, start=1
    ):
        existing = db.scalar(
            select(Skill).where(Skill.name == name)
        )

        if existing is None:
            db.add(
                Skill(
                    name=name,
                    category=category,
                    description=description,
                    is_published=True,
                    display_order=order,
                )
            )

    db.commit()


def main() -> None:
    db = SessionLocal()

    try:
        seed_database(db)
        print("Database seeding completed successfully.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
