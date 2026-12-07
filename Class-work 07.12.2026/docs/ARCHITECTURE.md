# Cloud LMS Architectural Design & Justification

## 1. System Components

- **Frontend (SPA / Static Web Client):** Serves course catalogs, interactive lesson views, assignment submission forms, and role-aware dashboards. Delivered globally via CDN/edge caching with low latency.
- **Backend API (Stateless REST Service):** Handles business logic, authentication/authorization checks, enrollment workflows, metadata persistence, and short-lived pre-signed file URLs. Statelessness allows horizontal auto-scaling.
- **Relational Database (PostgreSQL):** Stores structured entities (`users`, `courses`, `lessons`, `enrollments`, `submissions`, `audit_logs`) with ACID transactions, foreign key integrity, and point-in-time recovery (PITR).
- **Object Storage (S3-Compatible Blob Store):** Stores large binary course assets (HD video lectures, PDFs, slides, archives) and student submissions outside the database, reducing DB storage cost and enabling lifecycle tiering (Hot -> Infrequent Access -> Glacier/Archive).
- **Authentication & Authorization (JWT + RBAC + MFA):** Issues signed JWT access tokens with explicit roles (`student`, `instructor`, `admin`), enforces route- and resource-level permissions, and supports Multi-Factor Authentication (MFA) for privileged/instructor accounts.
- **Monitoring & Observability (Metrics, Logs, Alerts):** Exposes HTTP latency, request counts, error rates, and active enrollment metrics via `/metrics` (Prometheus), visualized in Grafana with alerting rules for high 5xx rates, DB connection saturation, or storage errors.
- **Backup & Disaster Recovery:** Automated daily encrypted PostgreSQL snapshots + continuous WAL archiving (RPO <= 15 min, RTO <= 1 hour) and cross-region/versioned object storage replication.

## 2. Service Model Justification: PaaS / Managed Containers (CaaS) + Selective SaaS

### Why PaaS / Container-as-a-Service (CaaS) as the Primary Model?
- **Balanced Control & Operational Overhead:** Unlike pure **IaaS** (where teams manually patch OS kernels, manage container runtimes, and configure load balancers), **PaaS / CaaS** (e.g., managed Kubernetes / container app platform + managed PostgreSQL + managed object storage) automates scaling, health checks, and OS patching while still giving full control over the FastAPI runtime, custom dependencies, and database schema.
- **Why not pure SaaS for the core LMS?** Off-the-shelf SaaS LMS platforms limit custom grading logic, deep internal integrations, and data sovereignty/customization. Building a custom cloud-native LMS on managed PaaS/CaaS components provides tailored workflows while offloading infrastructure undifferentiated heavy lifting.

## 3. Deployment Model Justification: Hybrid Cloud (Recommended for Institutional / Enterprise LMS)

### Why Hybrid Cloud?
- **Public Cloud Burst & Global Reach:** Frontend static assets, CDN edge nodes, scalable API containers, and large media storage run in the **Public Cloud** to handle unpredictable traffic spikes (e.g., exam periods, semester starts, live video/file downloads) with elastic auto-scaling.
- **Private / On-Premises Sensitive Data & Compliance:** Sensitive personal records (PII), compliance-regulated exam archives, or internal identity directories (LDAP/SSO) can reside in or synchronize with a **Private Cloud / On-Premises** zone over encrypted VPN/Direct Connect links.
- **Alternative (Pure Public Cloud):** If an institution has no on-premises footprint and low regulatory residency constraints, a **Multi-AZ Public Cloud** deployment is simpler to operate and avoids hybrid network complexity.
