from pipeline.domain.models import Interest

INTERESTS: list[Interest] = [
    Interest(
        name="LLM Model Release",
        search_prompt=(
            "A new foundation model or independent evaluation that changes which "
            "model developers would choose for coding, reasoning, Japanese-language "
            "work, or local inference. Compare actual tasks or independently "
            "reproducible benchmarks, model availability and licensing, and "
            "trade-offs in quality, latency, memory, or cost."
        ),
    ),
    Interest(
        name="Agent Application Design",
        search_prompt=(
            "An engineer builds, tests, or operates a coding agent or LLM application "
            "and explains what worked, what broke, and what they changed. Concrete "
            "implementations and trade-offs in agent harnesses, validating generated "
            "code, context management, tool interfaces, model routing, or evaluation. "
            "Open implementations and techniques developers can reuse across tools."
        ),
    ),
    Interest(
        name="Security, Vulnerabilities",
        search_prompt=(
            "Security incidents and vulnerability analyses that matter to software "
            "developers: compromised open-source packages, dependency or build "
            "infrastructure incidents, and flaws in widely used browsers, runtimes, "
            "and developer tools. Incident write-ups that explain who is affected, "
            "why a defense failed, or what developers can change in their own systems."
        ),
    ),
    Interest(
        name="Cloud, Infrastructure, Databases & Networking",
        search_prompt=(
            "First-hand accounts of a database, storage, or infrastructure decision: "
            "Postgres indexing and query trade-offs, reliability work, migrations, "
            "and production incidents with a concrete root cause and a fix. Measured "
            "comparisons of cost, performance, or operability that help practitioners "
            "choose or run a system, including open and self-hostable alternatives."
        ),
    ),
    Interest(
        name="Frontend",
        search_prompt=(
            "Changes to web standards, browsers, JavaScript and TypeScript, runtimes, "
            "or build tools that affect what developers can build or how they ship. "
            "Implementation write-ups, migration reports, and language or tooling "
            "changes explained with real examples, including consequential shifts "
            "in major open-source projects and their ecosystems."
        ),
    ),
    Interest(
        name="Hardware, Semiconductors & Gadgets",
        search_prompt=(
            "Hands-on systems and hardware engineering: running models on personal "
            "hardware, CPU and accelerator design, Linux memory and storage behavior, "
            "and interesting experiments under tight resource constraints. Measurements "
            "and technical explanations of what is feasible and why, including "
            "memory, throughput, power, and compatibility trade-offs."
        ),
    ),
    Interest(
        name="Software Design, Engineering Culture",
        search_prompt=(
            "A practitioner explains a software design or engineering trade-off "
            "through a real project: testing and verification, debugging, refactoring, "
            "architecture, code review, or maintaining software written with AI. "
            "Specific decisions, failures, or evidence that change how another "
            "engineer would approach similar work."
        ),
    ),
]
