# Job Search Automation

A Python-based job search automation tool that aggregates remote job listings from multiple job boards, enriches them using a locally hosted LLM, filters them according to user preferences, and ranks them by relevance.

## Features

- **Multi-source job aggregation** – retrieves job listings from RemoteOK and Remotive APIs.
- **Data normalization** – converts source-specific data into a common `Job` structure.
- **Deduplication** – identifies and removes duplicate job listings across sources.
- **AI-powered enrichment** – uses Ollama to extract skills, job roles, and seniority levels from job descriptions.
- **Enrichment caching** – stores AI-generated metadata in SQLite to avoid unnecessary repeated LLM calls.
- **Job filtering** – filters listings based on user-defined tags, role keywords, and minimum salary.
- **Relevance scoring** – applies deterministic Python-based scoring to rank matching jobs.
- **JSON reporting** – exports pipeline execution results and statistics to timestamped JSON files.
- **Automated testing** – includes tests for data processing, enrichment validation, caching, and pipeline functionality.

## Architecture

The application follows an Extract–Transform–Enrich–Filter–Rank pipeline:

1. **Extract** – retrieves job listings from RemoteOK and Remotive APIs.
2. **Normalize** – converts source-specific data into a common `Job` structure.
3. **Deduplicate** – identifies and removes duplicate listings.
4. **AI Enrichment** – extracts structured metadata (skills, role, seniority) using Ollama. Results are cached in SQLite.
5. **Filter** – removes listings that do not match user-defined criteria.
6. **Score** – calculates job relevance using deterministic Python logic.
7. **Sort & Select** – ranks results and selects the highest-scoring matches.
8. **Report** – saves pipeline execution details and statistics as JSON files in `debug_runs/`.

## Technology Stack

- **Python** – application logic and data processing.
- **Requests** – API communication.
- **Ollama** – local LLM inference.
- **SQLite** – persistent enrichment cache.
- **Pytest** – automated testing.

## Installation

Clone the repository:

```bash
git clone https://github.com/FFaryna/JobSearchAutomation.git
cd JobSearchAutomation
```

Create and activate a virtual environment.

**Windows:**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Linux / macOS:**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

## AI Setup

The project uses Ollama to run a local language model.

1. Install [Ollama](https://ollama.com/).
2. Download the model:

```bash
ollama pull llama3.2
```

3. Make sure the Ollama service is running before launching the application.

## Usage

Start the application:

```bash
python main.py
```

The application prompts the user for:

- **Tags** – technical skills or technologies of interest (e.g. Python, SQL, UiPath).
- **Keywords** – desired job roles (e.g. RPA Developer, Automation Engineer).
- **Minimum salary** – minimum acceptable salary.

The pipeline then retrieves, processes, enriches, filters, and ranks available listings.

Pipeline execution reports are saved as timestamped JSON files in the `debug_runs/` directory.

## Running Tests

Run the automated test suite:

```bash
python -m pytest
```

## Debug Mode

The application supports a debug mode that uses local JSON fixtures instead of making live API requests.

**PowerShell:**

```powershell
$env:DEBUG_MODE = "true"
```

**Linux / macOS:**

```bash
export DEBUG_MODE=true
```

Set `DEBUG_MODE` to `false` or unset it to use live API requests.

The JSON fixtures are stored in the project root.

## Project Structure

```text
JobSearchAutomation/
│
├── ai/
│   ├── prompts/
│   │   └── job_enrichment/
│   │       ├── system.md
│   │       └── user.md
│   └── job_enrichment.py
│
├── databases/
│   └── enrichment_cache.py
│
├── models/
│   ├── cached_enrichment.py
│   ├── job.py
│   └── pipeline_run_report.py
│
├── reports/
│   └── report_writer.py
│
├── scrapers/
│   ├── remoteok_scraper.py
│   └── remotivecom_scraper.py
│
├── tests/
│   ├── test_enrichment_cache.py
│   ├── test_job.py
│   ├── test_job_enrichment.py
│   ├── test_pipeline.py
│   └── test_salary.py
│
├── main.py
├── pipeline.py
├── requirements.txt
└── README.md
```

## Future Improvements

Potential extensions:

- Improve salary normalization across different formats and currencies.
- Refine job relevance scoring.
- Introduce CV-based job matching.
- Explore a graphical user interface.

## Disclaimer

This project was developed as a learning and portfolio project to practise Python development, API integration, data processing, automated testing, and local LLM integration.

Please respect the terms of service and usage policies of the external job board APIs.