import re
from pathlib import Path
from scrapers.remoteok_scraper import get_remoteok_jobs
from scrapers.remotivecom_scraper import get_remotive_jobs
from models.pipeline_run_report import PipelineRunReport
from ai.job_enrichment import enrich_job
from datetime import datetime
from databases.enrichment_cache import JobEnrichmentCache




TIMESTAMP = datetime.now().strftime("%d/%m %H:%M:%S")
BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "databases" / "job_cache.db"

TOP_VALUES = 10

## Used to clean user's input
def duplicate_quality_score(job):
    score = 0

    if job.salary_min:
        score += 1

    tags = job.tags or []
    if tags:
        score += len(job.tags) * 0.5

    if job.company:
        score += 1

    if job.title:
        score += 1

    return score

def clean_input(text): ### removes all special characters from the input [sentence] -> provides with the list of output
    cleaned_list = re.sub(r"[^\w]+", " ", text).lower().split()
    return cleaned_list

def deduplicate_job_listings(jobs_list, **kwargs):
    unique_jobs = {}
    duplicates = []

    for job in jobs_list:
        key = f"{job.title}|{job.company}"

        if key not in unique_jobs:
            unique_jobs[key] = job

        else:
            existing_job = unique_jobs[key]

            duplicates.append({
                "duplicate": job.title,
                "company": job.company,
            })

            current_score = duplicate_quality_score(job)
            existing_score = duplicate_quality_score(existing_job)

            if current_score > existing_score:
                unique_jobs[key] = job

    #### ============== REPORTING PART ==============
    deduplication_report = {
        "before": len(jobs_list),
        "after": len(unique_jobs),
        "removed": len(jobs_list) - len(unique_jobs),
        "examples": duplicates[:5]
    }

    return list(unique_jobs.values()), deduplication_report ## allows to retrieve the values from the dictionary created above, where each key is a concat of position + company. In this way, the final list can be used in the main.py

def filtering_jobs(jobs_list, minimum_sal):
    filtered_jobs = []

    removed = {
        "missing_title": 0,
        "low_salary": 0
    }

    for job in jobs_list:

        if not job.title:
            removed["missing_title"] += 1
            continue

        if job.salary_min and job.salary_min < minimum_sal:
            removed["low_salary"] += 1
            continue

        filtered_jobs.append(job)
    ### =================== reporting =====================

    filtering_report = {
        "before": len(jobs_list),
        "after": len(filtered_jobs),
        "removed": len(jobs_list) - len(filtered_jobs),
        "reasons": removed
    }

    return filtered_jobs, filtering_report

def role_matches_keywords(job, keywords):
    if not keywords:
        return True 
    
    searchable_role = f"{job.title} {job.ai_role or ''}".lower()

    return any(
        re.search(rf"\b{re.escape(keyword.lower())}\b", searchable_role)
        for keyword in keywords
    )

def filter_role_compatible_jobs(jobs_list, keywords):
    compatible_jobs = []
    removed = []

    for job in jobs_list:
        if role_matches_keywords(job, keywords):
            compatible_jobs.append(job)
        else:
            removed.append({
                "title": job.title,
                "company": job.company
            })

    report = {
        "before": len(jobs_list),
        "after": len(compatible_jobs),
        "removed": len(jobs_list) - len(compatible_jobs),
        "examples": removed[:5]
    }

    return compatible_jobs, report


def score_job(job, keywords, wanted_tags, minimum_sal):

    keywords_score = 0
    tag_score = 0
    salary_score = 0


    position = (job.title or "").lower()
    llm_role = (job.ai_role or "").lower()
    searchable_role = f"{position} {llm_role}" ### Merges both Ai defined position and declared role from the JSON of the job.


    all_tags = {
        *[t.lower() for t in job.tags],
        *[t.lower() for t in job.ai_tags]
    }

    for key in keywords:
        if key.lower() in searchable_role:
            keywords_score += 1.5

    for wanted_tag in wanted_tags:
        if wanted_tag.lower() in all_tags:
            tag_score += 2

    salary_min = job.salary_min or 0

    if salary_min >= minimum_sal * 1.2:
        salary_score += 2
    elif salary_min >= minimum_sal:
        salary_score += 1

    total_score = (keywords_score + tag_score + salary_score)
    job.score = total_score

    jobscore_breakdown = {
        "keyword_role": keywords_score,
        "tags": tag_score,
        "salary": salary_score,
        "total": total_score
    }

    return job, jobscore_breakdown

def return_highest_matches(count, jobs):
    sorted_jobs = sorted(jobs, key=lambda job: job.score, reverse=True)
    return sorted_jobs[:count]

def run_pipeline(keywords, tags, minimum_sal, top_n):

    # 0. PREPARE REPORTING FILE

    report = PipelineRunReport(
        timestamp=TIMESTAMP,
        user_input={
            "keywords": keywords,
            "tags": tags,
            "salary": minimum_sal
        }
    )

    # 0.1 Load in Cache for LLM:
    cache = JobEnrichmentCache(DATABASE_PATH)

    # 1. EXTRACT
    remotive_jobs = get_remotive_jobs()
    remoteok_jobs = get_remoteok_jobs()
    jobs = remoteok_jobs + remotive_jobs

    report.extraction = {
        "remotive": len(remotive_jobs),
        "remoteok": len(remoteok_jobs)
    }

    # 2. Deduplicate
    jobs, deduplication_report = deduplicate_job_listings(jobs)
    report.deduplication = deduplication_report

    # 3. FILTER
    filtered_jobs, filtering_report = filtering_jobs(
        jobs_list = jobs,
        minimum_sal=minimum_sal
    )

    report.filtering = filtering_report

    #4. AI enrichment
    for job in filtered_jobs:
        enrich_job(job, cache)

    report.ai_enrichment = {
        "jobs_processed": len(filtered_jobs),
        "LLM_attempts": cache.cache_misses,
        "previous_analyses_reused": cache.cache_hits,
        "successful_enrichments": sum(1 for job in filtered_jobs if job.ai_role != "unknown"),
        "failed_enrichments": sum(1 for job in filtered_jobs if job.ai_role == "unknown"),
        "examples": [
            {
                "title": job.title,
                "role": job.ai_role,
                "seniority": job.ai_seniority,
                "ai_tags": job.ai_tags
            }
            for job in filtered_jobs[:5]
        ]
    }

    # 5. ROLE ELIGIBILITY
    filtered_jobs, role_filter_report = filter_role_compatible_jobs(
        filtered_jobs,
        keywords
    )

    report.role_filtering = role_filter_report

    # 6. SCORE
    scoring_results = []

    for job in filtered_jobs:
        job, breakdown = score_job(
            job,
            keywords=keywords,
            wanted_tags=tags,
            minimum_sal=minimum_sal
        )

        scoring_results.append({
            "title": job.title,
            "company": job.company,
            "ai_role": job.ai_role,
            "ai_seniority": job.ai_seniority,
            "ai_tags": job.ai_tags,
            "salary_min": job.salary_min,
            "url": job.url,
            "score": job.score,
            "breakdown": breakdown
        })


    # 7. SORT + SELECT
    scoring_results = sorted(
        scoring_results,
        key=lambda x: x["score"],
        reverse=True
    )

    final_jobs = return_highest_matches(
        count=top_n,
        jobs=filtered_jobs
    )

    report.scoring = {
        "jobs_scored": len(filtered_jobs),
        "top_results": scoring_results[:4]
    }

    return final_jobs, report




