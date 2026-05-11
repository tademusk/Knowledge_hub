# Agentic Research Literature Pipeline (MVP) - Requirements

## 1. System Objective
Deploy a continuous, autonomous pipeline that automates the ingestion, categorization, and synthesis of academic literature at the intersection of AI, autonomous agents, and finance. This initiative also serves as a practical exploration of individual, AI-augmented development capabilities, and explores how individual, AI-augmented workflows can extend Alka's research infrastructure.

## 2. Historical Baseline
Foundational literature retrieval to date was executed manually utilizing Elicit AI, resulting in the static baseline maps represented in the "Top-of-Funnel Cartography v0.2". The MVP outlined here builds upon this baseline by transitioning from manual extraction to an automated, dynamic processing engine.

## 3. Functional Requirements (MVP)
The MVP will demonstrate the following baseline functionalities:

### 3.1 Automated Ingestion
The system must autonomously identify and retrieve relevant scientific literature published from 2020 onward.

### 3.2 Dynamic Synthesis
The system must autonomously cluster retrieved literature into thematic domains and synthesize findings, tailoring the research outputs specifically for organizational and strategic purposes.

## 4. Success Metrics
- Volume of relevant literature successfully processed.
- Formatting, clarity, and applied utility of the synthesized text deliverables.
- Demonstrated operational independence of the system.

## 5. MVP Requirements

### 5.1 Purpose
We are building an internal AI-powered research knowledge hub for a financial services and equity research startup.

The platform should automatically collect, organize, and summarize the latest academic research related to:
- Artificial intelligence
- Autonomous agents
- AI applications in finance

The system acts as an internal research assistant and knowledge base. It should help the team stay updated on important developments in AI research and generate readable summaries that can support product development and investment research.

This MVP is a proof of concept and learning tool before building a larger production-grade platform.

### 5.2 Main Goals
The MVP should:
- Automatically ingest research papers from arXiv.
- Store and organize papers in a database.
- Extract full text from papers when possible (preferred over metadata/abstract-only).
- Categorize papers into predefined research topics.
- Generate AI summaries and research reports.
- Provide a simple local dashboard to monitor the system.

### 5.3 Main Data Source
- Use arXiv only for the MVP.
- Prefer full-text academic papers where possible (not just metadata or abstracts).

### 5.4 Research Topics / Buckets
The MVP focuses on three categories, and each paper should be classified into one or more buckets:
- General AI
- Autonomous Agents
- Intersection of AI and Finance

### 5.5 UI Requirements (Local Dashboard)
The MVP should have a simple locally hosted web interface.

The dashboard should show:
- Total ingested articles
- Articles ingested today
- Report generation buttons

### 5.6 Report Buttons
There should be three report buttons:
- Last 7 days
- Last 6 months
- Last year

When clicked, each button should generate a report based on papers from the selected time period.

### 5.7 Report Requirements
Each report should:
- Be no more than around 5 pages.
- Group relevant papers into the three research buckets.
- List the important papers in each bucket.
- Provide a plain-English, LLM-generated summary of key themes and findings.
- Be accessible through a local URL after generation.

Out of scope for MVP (optional future features): email delivery, Slack delivery, PDF export, webhook delivery.

### 5.8 Technical Requirements (Local-First)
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

### 5.9 Delivery Requirements (Learning-Oriented Workflow)
We want this built through a workflow the developer can learn from, using tools like:
- Codex
- Claude Code / Claude Cowork
- GitHub repository

We want:
- A shared GitHub repo
- Clear commits and project structure
- Simple explanations
- Explanations suitable for a complete beginner

### 5.10 Client Expectations
The purpose is to:
- Prove the concept
- Help him understand the process
- Create something he can show the internal team
- Justify allocating more engineering resources later
