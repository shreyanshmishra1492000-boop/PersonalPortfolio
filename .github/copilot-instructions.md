# Portfolio Project Instructions

## Project owner

Shreyansh Mishra is a GenAI Software Developer and Full-Stack Developer.

## Project overview

Build a production-ready personal portfolio website presenting the owner's work and projects.

### Technology stack

- Frontend: HTML5, CSS3, and vanilla JavaScript.
- Backend: Python and FastAPI.
- Database: PostgreSQL hosted on Supabase, using SQLAlchemy ORM and Alembic migrations.
- Authentication: JWT and secure password hashing.
- Optional GenAI functionality: OpenAI API.
- Deployment: Vercel for the frontend and Render for the backend.

### Portfolio projects

1. **CampusBite** — A full-stack food ordering application featuring authentication, authorization, restaurant management, menu management, order workflows, and simulated payment transactions.
2. **SeatDesk** — A deployed intercity bus booking and operations platform featuring real-time seat inventory, 15-minute seat holds, concurrency management, role-based access control, cancellation refunds, transaction auditing, and natural-language trip search.
3. **EvalLedger** — An LLM evaluation and cost regression platform featuring token usage analysis, cost estimation, test-case evaluation, interactive reviews, success-rate graphs, and comparisons between different AI models.

## Development rules

- Do not introduce React, Next.js, Tailwind, TypeScript, or unnecessary frameworks.
- Follow a modular, maintainable, and readable architecture.
- Prioritize frontend UI development before backend implementation.
- Implement only the development phase explicitly requested. Never proceed automatically to another phase.
- Inspect existing files before modifying them.
- Preserve working features and avoid unnecessary rewrites.
- Never invent project statistics, employment experience, URLs, or performance metrics.
- Never hardcode API keys, database credentials, or authentication secrets. Use environment variables for sensitive configuration.
- Include meaningful comments where technical decisions require explanation.
- Maintain responsive design, accessibility, security, and performance.
- Keep implementation understandable so the owner can explain technical decisions during interviews.
- Do not implement application features unless the user explicitly requests them.
- When a request is limited to creating or updating project instructions, make only that documentation change and stop.

## Phase completion report

At the end of every requested development phase, report:

1. Files created or modified.
2. Features implemented.
3. Technical decisions and their purpose.
4. Commands required to run the application.
5. Tests executed and their actual results. Never claim tests passed unless they were actually executed.
6. A manual testing checklist.
7. Known limitations or pending issues.
8. A suggested Git commit message.
