from src.domain.models import Interest

INTERESTS: list[Interest] = [
    Interest(
        name="LLM Model Release",
        search_prompt=(
            "In-depth technical reporting on newly released large language models "
            "and foundation models, covering concrete benchmark scores, context "
            "window sizes, pricing per token, latency and throughput measurements, "
            "and side-by-side comparisons against prior generations and competing "
            "models. Prefer first-party release announcements from model labs and "
            "independent third-party evaluations with reproducible methodology "
            "over speculation or press-release rewrites."
        ),
    ),
    Interest(
        name="Agent Application Design",
        search_prompt=(
            "Practical engineering write-ups on building and operating LLM-powered "
            "applications and coding agents in production, including prompt caching, "
            "context engineering, tool and function calling design, model routing, "
            "evaluation harnesses, retrieval-augmented generation architecture, "
            "and agent orchestration patterns. Prefer hands-on accounts by "
            "practitioners that report what actually broke, cost figures, latency "
            "trade-offs, and design decisions with rationale, rather than "
            "introductory tutorials or vendor marketing."
        ),
    ),
    Interest(
        name="Security, Vulnerabilities",
        search_prompt=(
            "Detailed technical analysis of software vulnerabilities and supply "
            "chain attacks, including CVE breakdowns, exploit mechanics, "
            "compromised package and CI/CD pipeline incidents, malicious "
            "dependency campaigns, attacker infrastructure and attribution, and "
            "concrete remediation steps for developers. Prefer incident reports "
            "and vulnerability research from security vendors and researchers "
            "with reproduction details and timelines over general security "
            "awareness content."
        ),
    ),
    Interest(
        name="Cloud, Infrastructure, Databases & Networking",
        search_prompt=(
            "Engineering deep dives on large-scale cloud infrastructure, database "
            "architecture, and networking, including postmortems of production "
            "outages with root cause analysis, database sharding and migration "
            "case studies, query performance tuning, capacity planning, cost "
            "optimization, and infrastructure-as-code practices. Prefer first-hand "
            "accounts from the teams that operated the systems, with architecture "
            "diagrams, metrics, and lessons learned, over conceptual overviews."
        ),
    ),
    Interest(
        name="Frontend",
        search_prompt=(
            "Technical articles on frontend frameworks, programming language "
            "releases, build tooling, and developer toolchain evolution, including "
            "compiler and runtime performance improvements, migration experiences "
            "between frameworks or bundlers, type system changes, ecosystem survey "
            "results, and opinionated evaluations of when to adopt or avoid a "
            "technology. Prefer release notes with implementation detail and real "
            "migration retrospectives over listicles and beginner tutorials."
        ),
    ),
    Interest(
        name="Hardware, Semiconductors & Gadgets",
        search_prompt=(
            "Detailed coverage and reviews of computing hardware and "
            "semiconductors, including CPU, GPU, and SoC architecture, fabrication "
            "process nodes, memory and interconnect standards, measured benchmark "
            "and thermal and power-efficiency results, and laptop or device "
            "teardowns. Prefer reviews with independently measured numbers and "
            "architectural explanation over spec-sheet summaries and rumor "
            "roundups."
        ),
    ),
    Interest(
        name="Software Design, Engineering Culture",
        search_prompt=(
            "Thoughtful essays and conference talks on software design and "
            "engineering practice, including domain modeling, architecture and "
            "refactoring strategy, testing and code quality, how AI is changing "
            "the craft of software design, team productivity and organizational "
            "structure, and career growth for engineers. Prefer writing by "
            "experienced practitioners drawing on concrete project experience, "
            "including conference slide decks and talk write-ups, over generic "
            "motivational or productivity advice."
        ),
    ),
]

OUTPUT_ARTICLE_COUNT = 10
