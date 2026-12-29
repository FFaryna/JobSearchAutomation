# Job Search Automation

A Python-based job search automation tool that aggregates remote job listings from multiple job boards, enriches them using a locally hosted LLM, filters them according to user preferences, and ranks them by relevance.

The project is primarily a portfolio and engineering project focused on building a multi-source data pipeline, integrating an LLM into deterministic processing, and producing explainable ranking results.

## Current Status

**Version: v1.0 – Foundations**

The core pipeline is functional and has been tested end to end.

The application currently integrates:
- RemoteOK API
- Remotive API
- Local Ollama inference using `llama3.2`
- SQLite-based enrichment caching
- Deterministic filtering and ranking
- JSON pipeline reporting

This project is a proof of concept rather than a production-grade job search engine. Job availability, metadata quality, salary formats, and coverage depend on the external APIs.

## Features

- **Multi-source job aggregation** – retrieves job listings from RemoteOK and Remotive APIs.
- **Data normalization** – converts source-specific data into a common `Job` structure.
- **Deduplication** – identifies and removes duplicate job listings.
- **AI-powered enrichment** – uses Ollama to extract skills, job roles, and seniority levels from job descriptions.
- **Enrichment validation** – validates structured LLM responses and provides fallback data when responses are invalid or unavailable.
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

The LLM is intentionally used as an enrichment layer rather than as the entire search engine. Source data and deterministic processing remain responsible for the core pipeline behaviour.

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
- **Keywords** – desired job roles or relevant terms (e.g. RPA, Automation, Development).
- **Minimum salary** – minimum acceptable salary.

The pipeline then retrieves, processes, enriches, filters, and ranks available listings.

Pipeline execution reports are saved as timestamped JSON files in the `debug_runs/` directory.

## Job Model

All job-board responses are converted into a common `Job` dataclass. This allows the rest of the pipeline to operate independently of individual source schemas.

The model includes fields for:

- Job title, company, source, and URL
- Description and source tags
- Salary information and publication date
- AI-extracted skills, role, and seniority
- Relevance score

## LLM Enrichment

Job descriptions are processed using a locally hosted Ollama model.

**Current model:** `llama3.2`

The LLM extracts:

```text
role
seniority
skills
```

The enrichment layer implements:

- Prompt templates stored as separate Markdown files
- Structured JSON output
- Response validation
- Fallback output for invalid responses or errors
- SQLite caching
- Cache hit/miss tracking

Example enrichment output:

```json
{
    "role": "Senior DevOps Engineer",
    "seniority": "senior",
    "skills": [
        "Python",
        "AWS",
        "Terraform",
        "Kubernetes",
        "SQL"
    ]
}
```

The prompts instruct the model to focus on the advertised vacancy rather than unrelated technologies or company-wide technology catalogues.

## Ranking

The current ranking model is intentionally deterministic.

A job can receive points for:

### Role relevance

Role and keyword relevance is evaluated using the available job title and AI-extracted role information.

### Skill relevance

Requested skills are compared against source tags and AI-extracted skills.

### Salary

Jobs can receive additional points when the available minimum salary meets or exceeds the user's salary threshold.

The system also produces a score breakdown for debugging and analysis.

The LLM enriches job metadata; it does not make the final ranking decisions.

## Caching

LLM enrichment results are stored in:

```text
databases/job_cache.db
```

The cache avoids repeatedly processing previously enriched jobs.

Cache statistics are included in pipeline execution reports.

## Reports

Each pipeline execution generates a JSON report containing information about:

- Extraction
- Deduplication
- Filtering
- AI enrichment
- Role filtering
- Scoring

This makes it possible to inspect how the candidate pool changes throughout the pipeline.

## Running Tests

Run the automated test suite:

```bash
python -m pytest
```

The tests cover:

- `Job` model behaviour
- Salary parsing
- Enrichment response validation
- LLM fallback behaviour
- Enrichment cache hit/miss behaviour
- Pipeline functionality and scoring

The LLM layer is isolated through mocking where appropriate, allowing tests to run without making live LLM requests.

## Debug Mode

The application supports a `DEBUG_MODE` environment variable.

When enabled, the scrapers use locally stored JSON fixtures instead of making live API requests.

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

Debug mode is useful for repeatable development and testing without repeatedly querying external APIs.

## Project Structure

```text
JobSearchAutomation/
├── ai/
│   ├── prompts/
│   │   └── job_enrichment/
│   │       ├── system.md
│   │       └── user.md
│   └── job_enrichment.py
├── databases/
│   └── enrichment_cache.py
├── models/
│   ├── cached_enrichment.py
│   ├── job.py
│   └── pipeline_run_report.py
├── reports/
│   └── report_writer.py
├── scrapers/
│   ├── remoteok_scraper.py
│   └── remotivecom_scraper.py
├── tests/
│   ├── test_enrichment_cache.py
│   ├── test_job.py
│   ├── test_job_enrichment.py
│   ├── test_pipeline.py
│   └── test_salary.py
├── main.py
├── pipeline.py
├── requirements.txt
└── README.md
```

## Current Limitations

This project is a proof of concept and has several known limitations.

### Source coverage

The system only knows about jobs returned by the configured APIs. A missing result does not mean that no such job exists globally.

### Source data quality

Job boards provide inconsistent and sometimes low-quality data. Listings may contain:
- Generic titles
- Incomplete descriptions
- Malformed metadata
- Duplicated content
- Placeholder text
- Irrelevant or noisy descriptions

The pipeline therefore depends heavily on source quality.

### Salary normalization

Salary information is not fully standardized across providers, currencies, and salary periods.

### Location

Location-based filtering is not currently implemented as a first-class user constraint.

### LLM reliability

LLM enrichment is useful for normalization but is not treated as an unquestionable source of truth. Incorrect or incomplete source data can still result in incorrect enrichment.

### Search relevance

The current ranking model is deliberately simple and deterministic. It demonstrates the processing pipeline rather than competing with large commercial job-search platforms.

## Design Principles

### Separate data collection from processing

Individual job-board integrations normalize their data into the common `Job` model. The rest of the pipeline should not depend on provider-specific schemas.

### Prefer deterministic logic for explicit requirements

Requirements such as salary thresholds and role eligibility should be handled by explicit rules where reliable source data is available.

### Use AI where unstructured data creates value

The LLM is primarily used to extract structured information from job descriptions that cannot easily be normalized using simple source fields.

### Preserve uncertainty

Missing or uncertain information should remain unknown rather than being fabricated.

### Make the pipeline observable

Each major processing stage produces statistics that can be inspected through the pipeline report.

## Future Improvements

Potential extensions include:

- Additional job-board integrations
- Improved salary normalization across currencies and periods
- More advanced job relevance scoring
- Location and work-authorization filtering
- CV-based job matching
- A graphical user interface
- Improved role normalization and job-quality validation

## Purpose

This project is primarily a portfolio and engineering project.

It demonstrates practical experience with:

- Python application architecture
- REST API integration
- Data normalization and deduplication
- Deterministic filtering and ranking
- LLM integration and prompt engineering
- Structured LLM output validation
- SQLite caching
- Automated testing
- Debugging and pipeline observability

The project deliberately documents its limitations rather than presenting the proof of concept as a production-quality replacement for large-scale job platforms.

Please respect the terms of service and usage policies of the external job board APIs.
