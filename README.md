# Job Search Automation
 
A Python command-line tool that collects remote job listings from two job boards, enriches them with a locally hosted LLM, filters them by user preferences and ranks them with deterministic rules.
 
This is a learning and portfolio project, not a production-grade job search engine.
 
**Version:** v1.0 – Foundations
 
## What it demonstrates
 
- REST API integration and data normalization
- LLM integration with structured output validation and fallback
- SQLite caching
- Deterministic filtering and scoring in Python
- JSON execution reports
- Automated tests with mocking
 
## How it works
 
1. **Input** – the user provides tags, keywords and a minimum salary.
2. **Extract and normalize** – listings from RemoteOK and Remotive are mapped to a common `Job` dataclass.
3. **Deduplicate** – listings with exactly the same title and company are merged.
4. **Initial filter** – removes listings without a title, or with a known minimum salary below the threshold.
5. **AI enrichment** – Ollama (`llama3.2`) extracts `role`, `seniority` and `skills`. Results are cached in SQLite.
6. **Role filter** – keeps listings whose title or AI-extracted role matches at least one keyword.
7. **Score** – adds points for keywords, tags and salary.
8. **Output** – prints up to 15 top results and saves a JSON report.
 
The LLM does not sort the results, but the data it extracts affects which jobs pass the role filter and how they score.
 
## Requirements
 
- Python 3.10 or newer
- [Ollama](https://ollama.com/) running locally
 
## Installation
 
```bash
git clone https://github.com/FFaryna/JobSearchAutomation.git
cd JobSearchAutomation
python -m venv .venv
```
 
Activate the environment:
 
```powershell
# Windows
.venv\Scripts\Activate.ps1
```
 
```bash
# Linux / macOS
source .venv/bin/activate
```
 
Install the dependencies and download the model:
 
```bash
pip install -r requirements.txt
ollama pull llama3.2
```
 
## Usage
 
```bash
python main.py
```
 
| Input | Meaning |
|---|---|
| **Tags** | Skills that increase a job's score. They do not filter jobs. |
| **Keywords** | A job must match at least one. Leave empty to keep all jobs. |
| **Minimum salary** | A positive whole number. See the salary limitations below. |
 
Phrases are currently split into single words, so `Power Automate` is treated as `power` and `automate`.
 
## Scoring
 
| Criterion | Points |
|---|---:|
| Each keyword found in the title or AI role | +1.5 |
| Each requested tag found in source tags or AI skills | +2 |
| Known salary at least 120% of the minimum | +2 |
| Known salary at least the minimum | +1 |
 
Only one of the two salary bonuses applies.
 
## Cache and reports
 
Enrichment results are stored in `databases/job_cache.db`, identified by source and URL.
 
Reports are saved to `debug_runs/`, relative to the directory you run the program from. They contain statistics for each stage and the top four scoring results.
 
## Tests
 
```bash
python -m pytest
```
 
The tests cover the `Job` model, salary parsing, response validation, fallback for invalid responses, the cache, scoring and role filtering. LLM calls are mocked where needed.
 
Not covered: scraper normalization, deduplication, the salary filter and a full pipeline run.
 
## Debug mode
 
With `DEBUG_MODE=true`, the scrapers read local JSON files instead of calling the APIs.
 
The files `remoteok_raw.json` and `remotive_raw.json` are **not included** in the repository. Create them in the project root first.
 
```powershell
$env:DEBUG_MODE = "true"
```
 
```bash
export DEBUG_MODE=true
```
 
## Known limitations
 
**Salary**
- Listings with unknown salary are not filtered out.
- Currencies and pay periods are not normalized. Hourly rates are multiplied by 160, giving a monthly figure, which is compared directly with other values.
- Some formats are not recognized, and some ranges such as `$40-$50/hour` are parsed incorrectly.
 
**Matching**
- Role filtering matches whole words, while scoring matches substrings.
- Broad words can let unrelated roles through.
- For Remotive, source tags are generated from most words in the description, which can inflate scores.
 
**Reliability**
- Failed LLM enrichments are cached and not retried. Delete the database to retry them.
- Cached results do not expire when the description, prompt or model changes.
- If either job board request fails, the run may stop.
- Response validation checks data types, not whether the content is correct.
 
**Scope**
- There is no location filtering or graphical interface.
 
## Project structure
 
```text
JobSearchAutomation/
├── ai/
│   ├── prompts/job_enrichment/
│   │   ├── system.md
│   │   └── user.md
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
├── main.py
├── pipeline.py
└── requirements.txt
```
 
Please respect the terms of service of the job board APIs.
 
