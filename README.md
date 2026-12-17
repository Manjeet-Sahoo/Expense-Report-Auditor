# Expense-Report-Auditor

An AI-powered Expense Report Auditor built with Python, Gemini API, LangChain, LangGraph, and SQLite. It reviews invoices, detects duplicate bills, identifies calculation errors, checks business policy violations, and generates audit reports using AI agents and automated workflows.

The project uses AI agents to examine invoices, identify duplicate bills, detect calculation errors, check business policy violations and generate audit reports.

Instead of manually checking every invoice, users can ask the agent questions in natural language, such as checking a particular invoice or calculating the total amount of all bills.

## Project Overview

Expense Report Auditor is designed to simplify the invoice auditing process for a small business.

The system uses a main AI agent called **Shop Manager**, which understands user requests, plans tasks, uses available tools and delegates work to specialized subagents when needed.

The agent retrieves invoice information from a local SQLite database, performs checks using Python and SQL, compares results with business policies and presents its findings.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Main programming language |
| Google Gemini API | AI reasoning and natural language understanding |
| LangChain | Connects the language model with tools and application components |
| LangGraph | Manages agent workflows and execution steps |
| Deep Agents | Provides the main agent framework, planning and subagent capabilities |
| SQLite | Stores invoices, audit results, policies and memory |
| Python SQL tools | Retrieve and calculate invoice information |
| Filesystem workspace | Stores notes and generated audit reports |
| dotenv | Loads configuration and API credentials from environment variables |

## How the System Works

The application follows an agent-based workflow.

### 1. User Request

The user enters a request through the terminal using natural language.

Examples:

```text
Check invoice INV022
```

```text
Audit all invoices
```

```text
What is the total amount of all bills?
```

```text
Find duplicate invoices
```

The main agent interprets the request and decides which actions are required.

### 2. Main Agent: Shop Manager

The Shop Manager is the central agent.

Its responsibilities include:

1. Understanding the user's request.
2. Planning the required steps.
3. Selecting the appropriate tools.
4. Delegating tasks to subagents when necessary.
5. Reviewing and combining their findings.
6. Saving useful audit results and memory.
7. Presenting the final response.

The user does not need to manually choose which subagent should work.

### 3. Specialized Subagents

The system is designed with two specialized subagents.

**Invoice Review Helper**

Responsible for examining invoice details, including:

1. Supplier information.
2. Invoice numbers.
3. Subtotals, taxes and total amounts.
4. Duplicate invoices.
5. Missing information.
6. Incorrect dates and calculations.

**Shop Policy Helper**

Responsible for checking invoices against business policies.

It examines:

1. Expense limits.
2. Business spending rules.
3. Policy violations.
4. Unusual expenses.
5. Invoices that require further review.

The Shop Manager decides when delegation is useful and combines the findings.

### 4. SQLite Database

SQLite is used as the local database.

It stores the information required by the auditing system without needing a separate database server.

The demo database is designed around 30 fictional invoices with amounts in Indian Rupees (INR).

The demo invoices cover categories such as:

1. Product inventory.
2. Packaging.
3. Transportation.
4. Electricity.
5. Equipment.
6. Office supplies.
7. Maintenance.

The sample dataset includes different cases, such as valid invoices, duplicate bills, incorrect calculations, missing information and policy violations.

The database uses the following main tables:

| Table | Purpose |
|---|---|
| invoices | Stores invoice information |
| audit_results | Stores audit findings |
| shop_policies | Stores business expense policies |
| agent_memory | Stores useful information from previous tasks |
| LangGraph checkpoint tables | Store workflow state when configured |

The demo data should be initialized only when the database is empty.

### 5. Workspace

The agent uses a local filesystem workspace to organize its work.

The workspace is different from memory.

Workspace stores files and working documents, while memory stores useful information that the agent may need in future tasks.

The agent can use the workspace to save reports, notes and intermediate findings.

### 6. Agent Memory

The system uses SQLite to store persistent memory.

Memory can retain useful information such as:

1. Business policies.
2. Supplier information.
3. Previous audit findings.
4. Important decisions.
5. Lessons from earlier audits.

The goal is to let the agent reuse relevant information instead of starting every task without context.

Basic keyword based retrieval can be used without requiring a vector database.

LangGraph checkpointing can separately preserve workflow or conversation state when configured.

## Audit Workflow

The general workflow looks like this:

```text
          User Request
               |
               v
       Main Agent
       Shop Manager
               |
               v
       Understand Request
               |
               v
         Plan Task
               |
               v
       Retrieve Invoice Data
               |
               v
       Delegate When Needed
          /          \
         v            v
  Invoice Review   Shop Policy
      Helper          Helper
         \            /
          v          v
         Combine Findings
               |
               v
        Verify Results
               |
               v
        Save Audit Results
               |
               v
        Update Useful Memory
               |
               v
        Generate Report
               |
               v
        Present Final Result
```

For simple requests, the main agent can use the relevant database tools directly without needing to involve both subagents.

## Features

| Feature | Description |
|---|---|
| Individual Invoice Check | Examine a specific invoice by its ID |
| Full Invoice Audit | Review all available invoices |
| Duplicate Detection | Identify potentially duplicated bills |
| Calculation Verification | Check invoice totals and tax calculations |
| Policy Checking | Compare expenses with business rules |
| Supplier Analysis | Examine supplier information and flagged invoices |
| Natural Language Queries | Ask questions about invoices using ordinary language |
| Agent Delegation | Allow the main agent to use specialized subagents |
| Workspace | Store notes and generated reports |
| Persistent Memory | Retain useful information from previous tasks |
| Audit Reports | Present invoice findings in an organized format |

## Project Structure

The project is organized into separate files to keep the code manageable.

```text
Expense-Report-Auditor/
│
├── main.py
├── agent.py
├── database.py
├── demo_data.py
├── requirements.txt
├── .env.example
├── .gitignore
│
├── workspace/
│   ├── reports/
│   └── notes/
│
└── shop_auditor.db
```

The SQLite database file is generated locally and may be excluded from GitHub.

| File | Responsibility |
|---|---|
| main.py | Starts the application and handles user input |
| agent.py | Defines the main agent, subagents and agent workflow |
| database.py | Handles SQLite database operations |
| demo_data.py | Creates fictional demo invoices |
| requirements.txt | Lists required Python packages |
| .env.example | Shows the required environment variables |
| .gitignore | Excludes private and unnecessary files |
| workspace/ | Stores reports and working notes |
| shop_auditor.db | Local SQLite database |

The exact file structure may vary depending on the final implementation.

## Installation and Setup

### Requirements

1. Python 3.12 or compatible version.
3. Google Gemini API key.
4. Internet connection for Gemini API requests.

### Step 1. Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

```bash
cd Expense-Report-Auditor
```

### Step 2. Create a Virtual Environment

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\activate
```

### Step 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4. Configure the API Key

Create a `.env` file in the project folder.

Add your Gemini API key using the environment variable name expected by the application.

Example:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Never upload your actual `.env` file or expose your API key on GitHub.

### Step 5. Run the Application

```bash
python main.py
```

The application should initialize the demo database when necessary and start the agent interface.

## Example User Queries

Once the application is running, users can enter requests such as:

**Check a particular invoice**

```text
Check invoice INV022
```

**Audit every invoice**

```text
Audit all invoices
```

**Find duplicate bills**

```text
Find duplicate invoices
```

**Calculate total expenses**

```text
What is the total amount of all bills?
```

**Check policy violations**

```text
Find invoices that violate shop policies
```

**Analyze suppliers**

```text
Show suppliers with the most flagged invoices
```

**Use previous memory**

```text
What did you learn from previous audits?
```

**Retrieve the previous report**

```text
Show the last audit report
```

**Save a new policy**

```text
Save this shop policy in memory
```

These queries depend on the relevant tools and input handling being implemented in the application.

## Audit Results and Human Approval

The system is intended to classify its findings into categories such as:

**Clear:** No issue was detected by the configured checks.

**Flagged:** The invoice contains a possible error, unusual amount or policy violation.

**Needs Review:** More information or human verification is required.

The agent provides explanations for its findings.

It does not automatically approve invoices or initiate payments. Final decisions remain with a human.

## Why SQLite Instead of PostgreSQL?

SQLite was selected to keep the project lightweight and easy to run locally.

It does not require Docker or a separate database server.

It is suitable for this demonstration because the project uses a small fictional invoice dataset.

## Security and Privacy

1. API credentials are stored in `.env`.
2. `.env` is excluded through `.gitignore`.
3. Fictional invoice data is used for demonstration.
4. Database files can remain local.
5. Audit recommendations require human verification before approval.

Never commit real financial records or API credentials to a public repository.

## Project Scope and Limitations

AI-generated findings are not guaranteed to be correct. Important calculations should be verified using Python or SQL, and business decisions should be reviewed by a human.

The project uses SQLite rather than a production database server and does not automatically make payments.

## Future Improvements

1. Support for PDF invoice uploads.
2. OCR-based invoice extraction.
3. A web-based dashboard.
4. More advanced supplier analysis.
5. Exportable PDF and Excel audit reports.
6. Better audit history and reporting.
7. Additional validation and test coverage.
