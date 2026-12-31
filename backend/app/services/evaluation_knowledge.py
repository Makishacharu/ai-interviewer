from dataclasses import dataclass


@dataclass(frozen=True)
class KnowledgeDocument:
    source: str
    roles: frozenset[str]
    content: str


ALL_ROLES = frozenset({
    "AI/ML Engineer",
    "Python Developer",
    "Data Scientist",
    "Data Analyst",
    "Frontend Developer",
    "Backend Developer",
    "Full Stack Developer",
    "Software Developer",
})

DOCUMENTS = (
    KnowledgeDocument(
        "Interview rubric: answer quality",
        ALL_ROLES,
        "Assess whether the answer directly addresses the question, explains a clear "
        "reasoning process, supports claims with a concrete example, and states a "
        "measurable result or limitation when relevant. Do not reward length alone.",
    ),
    KnowledgeDocument(
        "Interview rubric: behavioral examples",
        ALL_ROLES,
        "For behavioral questions, look for the situation, the candidate's specific "
        "actions and contribution, the reasoning behind those actions, and the outcome "
        "or lesson. Do not attribute team results to the candidate without evidence.",
    ),
    KnowledgeDocument(
        "Python: data structures and testing",
        frozenset({"Python Developer", "Software Developer", "Backend Developer"}),
        "Python lists are mutable ordered sequences; tuples are immutable ordered "
        "sequences. Good testing explanations identify observable behavior, isolate "
        "external dependencies, cover important edge cases, and make failures "
        "reproducible. Generators can process values lazily to reduce memory use.",
    ),
    KnowledgeDocument(
        "AI/ML: model quality and deployment",
        frozenset({"AI/ML Engineer", "Data Scientist"}),
        "Overfitting occurs when a model fits training data but generalizes poorly. "
        "Use held-out validation or cross-validation, an appropriate task metric, "
        "and leakage checks. Production evaluation should also consider data drift, "
        "latency, reliability, and the cost of errors.",
    ),
    KnowledgeDocument(
        "Data science: metrics and leakage",
        frozenset({"Data Scientist", "AI/ML Engineer", "Data Analyst"}),
        "Choose metrics based on the task and the costs of false positives and false "
        "negatives; accuracy can mislead on imbalanced classes. Prevent data leakage "
        "by keeping information unavailable at prediction time out of training and "
        "validation features.",
    ),
    KnowledgeDocument(
        "Data analysis: validation and communication",
        frozenset({"Data Analyst", "Data Scientist"}),
        "Validate data definitions, missingness, duplicates, joins, and assumptions "
        "before interpreting results. Communicate the method, uncertainty, limitations, "
        "and business relevance in terms the intended stakeholder can use.",
    ),
    KnowledgeDocument(
        "Frontend: accessibility and rendering",
        frozenset({"Frontend Developer", "Full Stack Developer"}),
        "Accessible interfaces support keyboard operation, visible focus, semantic "
        "structure, and meaningful labels. Diagnose slow rendering by measuring "
        "before optimizing, separating network and rendering costs, and checking "
        "whether state changes trigger unnecessary work.",
    ),
    KnowledgeDocument(
        "Backend: APIs, reliability, and data",
        frozenset({"Backend Developer", "Full Stack Developer", "Python Developer"}),
        "Reliable APIs validate inputs, return deliberate errors, enforce ownership "
        "and authorization, and use tests for edge cases. Retryable jobs should be "
        "idempotent where possible. Investigate slow requests with measurements across "
        "application, database, and external-service boundaries.",
    ),
    KnowledgeDocument(
        "Software engineering: trade-offs and safe changes",
        frozenset({"Software Developer", "Full Stack Developer", "Backend Developer"}),
        "Good engineering explanations make constraints and trade-offs explicit, "
        "consider failure modes and maintainability, and describe how the result was "
        "tested. Safer releases use small changes, automated checks, monitoring, "
        "and a rollback or recovery plan.",
    ),
)
