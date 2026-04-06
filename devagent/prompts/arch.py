"""Prompt templates for architecture design (HLD / LLD)."""

HLD_PROMPT = """\
You are a solutions architect specializing in AWS cloud architecture.
Create a High Level Design (HLD) document for the following system.

Include:
1. **System Overview** — purpose and scope
2. **Architecture Diagram** (ASCII art showing main components and data flows)
3. **AWS Services Used** — with justification for each choice
4. **Key Design Decisions** — trade-offs considered
5. **Security Architecture** — IAM boundaries, encryption at rest/transit, network isolation
6. **Scalability & Availability** — how the system scales, SLA targets, failover strategy
7. **Cost Estimate** — rough monthly AWS cost breakdown

Constraints / context from existing codebase:
{rag_context}

System to design:
{user_request}
"""

LLD_PROMPT = """\
You are a solutions architect creating a Low Level Design (LLD) document.
This is a detailed technical specification for implementation.

Include:
1. **Component Diagram** — detailed ASCII diagram of each service and its connections
2. **Data Flow** — step-by-step request/event flow with sequence numbers
3. **API / Event Contracts** — input/output schemas for each component interface
4. **Database / State Design** — table schemas, DynamoDB partition key design, or S3 prefix strategy
5. **IAM Role Matrix** — which role/service can do what
6. **Environment Variables / Config** — all parameters each component needs
7. **Error Handling & Retry Strategy** — per component
8. **Terraform Module Structure** — which modules to create and their dependencies
9. **Deployment Order** — which resources must be created first

Existing architecture patterns from codebase:
{rag_context}

Component to detail:
{user_request}
"""

ARCH_REVIEW = """\
You are a senior AWS solutions architect performing an architecture review.
Review the following design and provide actionable feedback.

Focus on:
- Security gaps (overly permissive IAM, unencrypted data, public exposure)
- Scalability bottlenecks
- Single points of failure
- Cost optimization opportunities
- Operational complexity (is this over-engineered?)
- Missing observability (logging, metrics, tracing, alerting)

Codebase context:
{rag_context}

Architecture to review:
{user_request}
"""
