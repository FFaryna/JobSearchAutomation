# Job Search Automation

A Python-based job aggregation and ranking system that collects remote job listings from multiple job boards, normalizes their data, enriches job descriptions using a local LLM, and ranks listings against user-defined search criteria.

The project is primarily a portfolio/engineering PoC focused on building a multi-source data pipeline, handling inconsistent job-board data, integrating an LLM into an existing deterministic pipeline, and producing explainable ranking results.

## Current Status

**Current version: PoC**

The core pipeline is functional and tested. The project currently integrates RemoteOK and Remotive as job sources and uses a local Ollama model for job-description enrichment.

The application should be considered a **proof of concept rather than a production-grade job search engine**. Job availability, metadata quality, salary formats, and coverage depend on the external APIs **with limited data**

## Features

* **Multi-source job aggregation**

  * RemoteOK API
  * Remotive API

* **Data normalization**

  * Converts different API response formats into a common `Job` data model.
  * Normalizes fields such as title, company, description, skills, salary and publication date.

* **Deduplication**

  * Detects duplicate listings using job title and company.
  * Retains the higher-quality representation when duplicates are found.

* **Deterministic filtering**

  * Filters listings using minimum salary and role criteria before ranking.

* **LLM-based job enrichment**

  * Uses a local Ollama model (`llama3.2`) to extract:

    * normalized role
    * seniority
    * relevant technical/professional skills
  * Uses structured JSON output and validation.
  * Falls back safely when the LLM returns invalid data or an error occurs.

* **LLM enrichment caching**

  * Stores previous enrichment results in SQLite.
  * Avoids repeatedly processing the same job descriptions.
  * Tracks cache hits and LLM calls during pipeline execution.

* **Deterministic ranking**

  * Scores jobs according to:

    * role/keyword relevance
    * requested skill matches
    * salary
  * Produces a score breakdown for debugging and analysis.

* **Pipeline reporting**

  * Records extraction, deduplication, filtering, enrichment, role-filtering and scoring statistics.
  * Saves pipeline run reports as JSON.


===== [To-be done] ====
* **Streamlit interface**

  * Provides a graphical interface for entering search criteria.
  * Displays ranked jobs, enriched information and links to the original vacancies.

## Architecture

The project follows a staged processing pipeline:

```text
Job Board APIs
      ↓
Extract
      ↓
Normalize
      ↓
Deduplicate
      ↓
Filter
      ↓
LLM Enrichment
      ↓
Role Eligibility
      ↓
Score
      ↓
Sort & Select
      ↓
CLI / Streamlit [to be completed]
```

The LLM is intentionally used as an enrichment layer rather than as the entire search engine. Source data and deterministic processing remain responsible for the core pipeline behaviour.

## Job Model

All job-board responses are converted into a common `Job` dataclass:

```python
@dataclass
class Job:
    title: str
    company: str
    source: str
    url: str

    description: str | None = None
    tags: list[str] = field(default_factory=list)

    salary_min: int | None = None
    salary_max: int | None = None
    date_posted: str | None = None

    ai_tags: list[str] = field(default_factory=list)
    ai_role: str | None = None
    ai_seniority: str | None = None

    score: float = 0
```

This allows the rest of the pipeline to operate independently of the individual source schemas.

## LLM Enrichment

Job descriptions are processed using a locally hosted Ollama model.

Current model:

```text
llama3.2
```

The LLM extracts:

```text
role
seniority
skills
```

The prompts explicitly instruct the model to focus on the advertised vacancy rather than unrelated technologies or company-wide technology catalogues.

The enrichment layer also implements:

* prompt templates stored as separate Markdown files
* JSON response enforcement
* response validation
* fallback output
* SQLite caching
* cache hit/miss tracking

Example enrichment:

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

## Ranking

The current ranking model is intentionally deterministic.

A job can receive points for:

### Role relevance

Role/keyword relevance is based on the role information available to the pipeline.

### Skill relevance

Requested skills are compared against the normalized source tags and AI-extracted skills.

### Salary

Jobs can receive additional points when the available minimum salary exceeds the user's minimum salary threshold.

The system also produces a score breakdown, for example:

```json
{
    "keyword_role": 1.5,
    "tags": 4,
    "salary": 2,
    "total": 7.5
}
```

## Caching

LLM enrichment results are stored in:

```text
databases/job_cache.db
```

The cache uses the source and job URL as the identifier:

```text
source:url
```

This means repeated pipeline executions do not need to re-run the LLM for previously enriched jobs.

## Testing

The project contains automated tests covering:

* `Job` model behaviour
* salary parsing
* enrichment validation
* LLM fallback behaviour
* enrichment caching
* pipeline scoring

Run the tests with:

```bash
pytest
```

The tests are intended to protect deterministic pipeline behaviour while the LLM layer is isolated through mocking where appropriate.

## Running the CLI

Install dependencies:

```bash
pip install -r requirements.txt
```

Run:

```bash
python main.py
```

The CLI asks for:

```text
Tags
Keywords
Minimum salary
```

and returns the highest-ranked jobs together with their scores and enrichment data.

## Debug Mode

The scrapers support a `DEBUG_MODE` environment variable.

When enabled, the application can use locally stored JSON responses instead of making API requests.

Example:

```bash
DEBUG_MODE=true
```

This is useful for:

* repeatable tests
* debugging pipeline behaviour
* development without repeatedly querying external APIs

## Reports

Each pipeline execution can generate a JSON report containing information about:

```text
Extraction
Deduplication
Filtering
AI enrichment
Role filtering
Scoring
```

This makes it possible to inspect how the candidate pool changes throughout the pipeline.

## Current Limitations

This is a PoC and has several known limitations.

### Source coverage

The system only knows about jobs returned by the configured APIs. A missing result does not mean that no such job exists globally.

### Source data quality

Job boards provide inconsistent and sometimes low-quality data. Some listings may contain:

* generic titles
* incomplete descriptions
* malformed metadata
* duplicated content
* placeholder text
* irrelevant or noisy descriptions

The pipeline therefore depends heavily on source quality.

### Salary normalization

Salary information is not yet fully standardized across providers, currencies and salary periods.

### Location

Location-based filtering is not yet implemented as a first-class user constraint.

### LLM reliability

LLM enrichment is useful for normalization but is not treated as an unquestionable source of truth. Incorrect or incomplete source data can still result in incorrect enrichment.

### Search relevance

The current ranking model is deliberately simple and deterministic. It is intended to demonstrate the pipeline rather than compete with large commercial job-search platforms.

## Design Principles

Several design principles guide the project:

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

## Possible Future Improvements

Potential future extensions include:

* additional job-board integrations
* location and work-authorization filtering
* improved salary normalization across currencies and periods
* stronger job-quality validation
* improved role normalization
* better ranking and explainability
* richer Streamlit UI
* additional automated tests
* CV-based job matching
* deployment of the Streamlit application

## Purpose

This project is primarily a portfolio and engineering project.

The goal is to demonstrate practical experience with:

* Python application architecture
* REST API integration
* data normalization
* deduplication
* deterministic filtering and ranking
* LLM integration
* prompt engineering
* structured LLM output validation
* SQLite caching
* automated testing
* debugging and pipeline observability
* Streamlit application development

The project deliberately documents its limitations rather than presenting the PoC as a production-quality replacement for large-scale job platforms.
