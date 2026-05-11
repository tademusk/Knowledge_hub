# MVP Requirements - AI Research Knowledge Hub

## Purpose
We are building an internal AI-powered research knowledge hub for a financial services and equity research startup.

The platform should automatically collect, organize, and summarize the latest academic research related to:
- Artificial intelligence
- Autonomous agents
- AI applications in finance

The system acts as an internal research assistant and knowledge base. It should help the team stay updated on important developments in AI research and generate readable summaries that can support product development and investment research.

This MVP is a proof of concept and learning tool before building a larger production-grade platform.

## Main Goals
The MVP should:
- Automatically ingest research papers from arXiv.
- Store and organize papers in a database.
- Extract full text from papers when possible (preferred over metadata/abstract-only).
- Categorize papers into predefined research topics.
- Generate AI summaries and research reports.
- Provide a simple local dashboard to monitor the system.

## Main Data Source
- Use arXiv only for the MVP.
- Prefer full-text academic papers where possible (not just metadata or abstracts).

## Research Topics / Buckets
The MVP focuses on three categories, and each paper should be classified into one or more buckets:
- General AI
- Autonomous Agents
- Intersection of AI and Finance

## UI Requirements (Local Dashboard)
The MVP should have a simple locally hosted web interface.

The dashboard should show:
- Total ingested articles
- Articles ingested today
- Report generation buttons

## Report Buttons
There should be three report buttons:
- Last 7 days
- Last 6 months
- Last year

When clicked, each button should generate a report based on papers from the selected time period.

## Report Requirements
Each report should:
- Be no more than around 5 pages.
- Group relevant papers into the three research buckets.
- List the important papers in each bucket.
- Provide a plain-English, LLM-generated summary of key themes and findings.
- Be accessible through a local URL after generation.

Out of scope for MVP (optional future features): email delivery, Slack delivery, PDF export, webhook delivery.

## Technical Requirements (Local-First)
The MVP should be simple and local-first.

Expected architecture:
- Local web app
- arXiv ingestion pipeline
- Database for papers and metadata
- Embedding/classification layer
- Report generation module
- Basic deduplication logic
- Simple local dashboard

Out of scope for MVP (future-stage items): cloud infrastructure such as AWS, ECS, CloudWatch, queues, monitoring, and scaling.

## Delivery Requirements (Learning-Oriented Workflow)
We want this built through a workflow the developer can learn from, using tools like:
- Codex
- Claude Code / Claude Cowork
- GitHub repository

We want:
- A shared GitHub repo
- Clear commits and project structure
- Simple explanations
- Explanations suitable for a complete beginner

## Client Expectations
The purpose is to:
- Prove the concept
- Help him understand the process
- Create something he can show the internal team
- Justify allocating more engineering resources later
