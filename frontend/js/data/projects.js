export const projectFilters = [
  { label: "All projects", value: "all" },
  { label: "Full-stack", value: "Full-stack" },
  { label: "Booking", value: "Booking" },
  { label: "Generative AI", value: "Generative AI" },
];

export const projects = [
  {
    id: "campusbite",
    name: "CampusBite",
    status: "Portfolio project",
    categories: ["Full-stack"],
    image: "assets/images/projects/campusbite-placeholder.svg",
    imageAlt: "Local illustration of a restaurant menu and food ordering interface",
    description:
      "A full-stack food ordering application connecting customer orders with restaurant and menu management.",
    technologyTags: ["Python", "FastAPI", "PostgreSQL", "JWT"],
    features: [
      "Authentication and role-based authorization",
      "Restaurant and menu management",
      "Order workflows",
      "Simulated payment transactions",
    ],
    caseStudy: {
      problem:
        "A food ordering experience has to connect customer ordering with restaurant operations, menu data, and a clear order lifecycle.",
      solution:
        "CampusBite brings restaurant and menu management together with customer ordering and simulated payment transactions.",
      architecture:
        "The high-level product flow connects the customer and restaurant interfaces to application services and persistent data. Authorization separates role-specific operations, while order and simulated payment workflows remain explicit parts of the application.",
      challenges: [
        "Keeping restaurant management, menu updates, and customer ordering coherent across roles.",
        "Representing order progression clearly without treating simulated payments as real transactions.",
      ],
    },
    githubUrl: "",
    liveDemoUrl: "",
  },
  {
    id: "seatdesk",
    name: "SeatDesk",
    status: "Deployed",
    categories: ["Full-stack", "Booking"],
    image: "assets/images/projects/seatdesk-placeholder.svg",
    imageAlt: "Local illustration of an intercity bus seat selection interface",
    description:
      "A deployed intercity bus booking and operations platform built around live seat inventory and reliable trip workflows.",
    technologyTags: ["Python", "FastAPI", "PostgreSQL", "JWT"],
    features: [
      "Real-time seat inventory and 15-minute seat holds",
      "Concurrency management and role-based access",
      "Cancellation refunds and transaction auditing",
      "Natural-language trip search",
    ],
    caseStudy: {
      problem:
        "Intercity booking needs to prevent conflicting seat selections while giving passengers and operators a clear view of trip availability.",
      solution:
        "SeatDesk combines real-time seat inventory with timed holds, role-based operations, cancellation refunds, and natural-language trip search.",
      architecture:
        "The high-level flow links trip search to seat inventory, timed holds, booking and cancellation workflows, and transaction audit records. Seat availability and hold expiry are central to the booking lifecycle.",
      challenges: [
        "Managing concurrent requests against shared seat inventory.",
        "Coordinating 15-minute holds with booking completion and cancellation refunds.",
        "Keeping operational actions and transaction history auditable.",
      ],
    },
    githubUrl: "",
    liveDemoUrl: "",
  },
  {
    id: "evalledger",
    name: "EvalLedger",
    status: "Portfolio project",
    categories: ["Generative AI"],
    image: "assets/images/projects/evalledger-placeholder.svg",
    imageAlt: "Local illustration of an LLM evaluation dashboard with usage and cost charts",
    description:
      "An LLM evaluation and cost regression platform for inspecting usage, reviewing test cases, and comparing models.",
    technologyTags: ["Python", "OpenAI API", "LLM evaluation", "Cost analysis"],
    features: [
      "Token usage analysis and cost estimation",
      "Test-case evaluation and interactive reviews",
      "Success-rate graphs",
      "Comparisons between AI models",
    ],
    caseStudy: {
      problem:
        "Model evaluation needs a way to connect test-case outcomes with token usage and estimated cost so regressions and model differences are easier to inspect.",
      solution:
        "EvalLedger brings evaluation results, usage analysis, cost estimation, interactive review, and model comparisons into one workflow.",
      architecture:
        "The high-level flow moves from model and test-case inputs to evaluation results, token and cost analysis, then to review and comparison views.",
      challenges: [
        "Making model results comparable across test cases without obscuring individual outcomes.",
        "Presenting token usage and estimated cost alongside success-rate trends.",
        "Supporting human review as part of the evaluation workflow.",
      ],
    },
    githubUrl: "",
    liveDemoUrl: "",
  },
];
