import ollama, json, datetime
from pathlib import Path
from databases.enrichment_cache import JobEnrichmentCache
from models.job import Job
from models.cached_enrichment import CachedEnrichment


PROMPT_DIR = Path(__file__).parent / "prompts" / "job_enrichment"
LLM_MODEL = "llama3.2"

def load_prompts() -> tuple[str, str]:
    user_prompt_path = Path(PROMPT_DIR / "user.md")
    system_prompt_path = Path(PROMPT_DIR / "system.md")

    user_prompt = user_prompt_path.read_text()
    system_prompt = system_prompt_path.read_text()

    return user_prompt, system_prompt


def create_user_prompt(user_prompt: str, job_description: str) -> str:
    user_prompt = user_prompt.replace("{{job_description}}", job_description)

    return user_prompt

def validate_enrichment(data: dict) -> bool: ##Safeguard to check whether the LLM extracted datapoints contain exact datatypes/useful data
    if not isinstance(data, dict):
        return False

    return (
        isinstance(data.get("skills"), list)
        and all(isinstance(skill, str) for skill in data["skills"])
        and isinstance(data.get("role"), str)
        and isinstance(data.get("seniority"), str)
    )

def fallback_llm_output() -> dict[str, object]:
    return {
        "skills": [],
        "role": "unknown",
        "seniority": "unknown",
    }

def extract_job_metadata(user_prompt: str, system_prompt: str) -> dict:
    try:
        response = ollama.chat(
            model=LLM_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt
                },
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            options={
                'temperature' : 0
            },
            format="json"
        )

    except ollama.ResponseError as e:
        print(e.error)
        return fallback_llm_output()

    except Exception as e:
        print(e)
        return fallback_llm_output()

    try:
        parsed_response = json.loads(response.message.content)

        if validate_enrichment(parsed_response):
            return parsed_response

        return fallback_llm_output()

    except json.JSONDecodeError:
        return fallback_llm_output()

def enrich_job(job: Job, cache: JobEnrichmentCache) -> Job:

    if not job.description:
        return job

    user_prompt, system_prompt = load_prompts()

### Check if the result is within cached LLM database to avoid processing time
    identifier = f"{job.source}:{job.url}"
    cached = cache.get(identifier)

    if cached:
        job.ai_role = cached.ai_role
        job.ai_seniority = cached.ai_seniority
        job.ai_tags = cached.ai_tags

### If not, call LLM as usual
    else:
        user_prompt = create_user_prompt(
            user_prompt=user_prompt,
            job_description=job.description or ""
        )

        metadata = extract_job_metadata(user_prompt, system_prompt)

        job.ai_role = metadata["role"]
        job.ai_seniority = metadata["seniority"]
        job.ai_tags = metadata["skills"]

        created_at = datetime.datetime.now().strftime("%d/%m/%Y %H:%M")

### Store result of LLM into Cache:

        cached_object = CachedEnrichment(
            id=None,
            identifier=identifier,
            ai_role=job.ai_role,
            ai_seniority=job.ai_seniority,
            ai_tags=job.ai_tags,
            created_at=created_at
        )

        cache.save(cached_object)



    return job
