from ai.job_enrichment import create_user_prompt, validate_enrichment, fallback_llm_output, enrich_job, extract_job_metadata
from models.job import Job
from models.cached_enrichment import CachedEnrichment
from databases.enrichment_cache import JobEnrichmentCache

def test_create_user_prompt_replace_description():
    template = """
    Analyse:

    {{job_description}}
    """

    result = create_user_prompt(
        template,
        "Python Developer with Aws experience"
    )

    assert "{{job_description}}" not in result
    assert "Python Developer with Aws experience" in result


def test_valid_enrichment_response():
    data = {
        "skills": [
            "Python",
            "AWS",
            "SQL"
        ],
        "role": "Backend Developer",
        "seniority": "Junior"
    }

    assert validate_enrichment(data) is True

def test_invalid_enrichment_response():
    data = {
        "skills": [
            "Python",
            "AWS",
            "SQL"
    ]}

    assert validate_enrichment(data) is False


def test_fallback_output():

    result = fallback_llm_output()

    assert result["skills"] == []
    assert result["role"] == "unknown"
    assert result["seniority"] == "unknown"


def test_job_enrichment(mocker, tmp_path):

    cache = JobEnrichmentCache(tmp_path / "test_cache.db")
    fake_response = {
        "skills": [
            "Python",
            "AWS"
        ],
        "role": "Backend Developer",
        "seniority": "Junior"
    }

    mocker.patch(
        "ai.job_enrichment.extract_job_metadata",
        return_value = fake_response,
    )

    job = Job(
        title="Python Developer",
        company="Amazon",
        source="remoteok",
        url="https://example.com",
        description="Python developer using AWS"
    )


    result = enrich_job(job, cache)

    assert result.ai_tags == [
        "Python",
        "AWS"
    ]

    assert result.ai_role == "Backend Developer"
    assert result.ai_seniority == "Junior"

def test_job_without_description_is_not_enriched(tmp_path):
    cache = JobEnrichmentCache(tmp_path / "test_cache.db")

    job = Job(
        title="Python Developer",
        company="Amazon",
        source="remoteok",
        url="https://example.com"
    )

    result = enrich_job(job, cache)

    assert result.ai_tags == []
    assert result.ai_role is None
    assert result.ai_seniority is None

def test_invalid_enrichment_response_not_dict():
    data = ["Python", "SQL"]

    assert validate_enrichment(data) is False


def test_invalid_enrichment_skills_string_not_list():
    data = {
        "skills": "Python",
        "role": "Backend Developer",
        "seniority": "Junior"
    }

    assert validate_enrichment(data) is False


def test_invalid_enrichment_skills_contains_non_string():
    data = {
        "skills": ["Python", 123],
        "role": "Backend Developer",
        "seniority": "Junior"
    }

    assert validate_enrichment(data) is False


def test_invalid_enrichment_role_none():
    data = {
        "skills": ["Python"],
        "role": None,
        "seniority": "Junior"
    }

    assert validate_enrichment(data) is False


def test_invalid_enrichment_role_integer():
    data = {
        "skills": ["Python"],
        "role": 123,
        "seniority": "Junior"
    }

    assert validate_enrichment(data) is False


def test_invalid_enrichment_seniority_none():
    data = {
        "skills": ["Python"],
        "role": "Backend Developer",
        "seniority": None
    }

    assert validate_enrichment(data) is False


def test_invalid_enrichment_seniority_integer():
    data = {
        "skills": ["Python"],
        "role": "Backend Developer",
        "seniority": 123
    }

    assert validate_enrichment(data) is False

def test_valid_enrichment_unknown_values():
    data = {
        "skills": [],
        "role": "unknown",
        "seniority": "unknown"
    }

    assert validate_enrichment(data) is True


def test_extract_metadata_invalid_json(mocker):
    mock_response = mocker.Mock()
    mock_response.message.content = "This is not JSON"

    mocker.patch(
        "ai.job_enrichment.ollama.chat",
        return_value=mock_response
    )

    result = extract_job_metadata("user prompt", "system prompt")

    assert result == fallback_llm_output()

def test_extract_metadata_json_not_dict(mocker):
    mock_response = mocker.Mock()
    mock_response.message.content = '["Python", "SQL"]'

    mocker.patch(
        "ai.job_enrichment.ollama.chat",
        return_value=mock_response
    )

    result = extract_job_metadata("user prompt", "system prompt")

    assert result == fallback_llm_output()

def test_job_enrichment_cache_hit(mocker, tmp_path):
    cache = JobEnrichmentCache(tmp_path / "test_cache.db")

    enrichment = CachedEnrichment(
        id=0,
        identifier="remoteok:https://example.com",
        ai_role="RPA Developer",
        ai_seniority="Mid",
        ai_tags=["Python", "UiPath"],
        created_at="2026-08-11 23:45:00"
    )

    cache.save(enrichment)

    mock_extract = mocker.patch(
        "ai.job_enrichment.extract_job_metadata"
    )

    job = Job(
        title="Python Developer",
        company="Amazon",
        source="remoteok",
        url="https://example.com",
        description="Python developer using AWS"
    )

    result = enrich_job(job, cache)

    assert result.ai_role == "RPA Developer"
    assert result.ai_seniority == "Mid"
    assert result.ai_tags == ["Python", "UiPath"]

    mock_extract.assert_not_called()

def test_job_enrichment_cache_miss(mocker, tmp_path):
    cache = JobEnrichmentCache(tmp_path / "test_cache.db")

    fake_response = {
        "skills": ["Python", "AWS"],
        "role": "Backend Developer",
        "seniority": "Junior"
    }

    mock_extract = mocker.patch(
        "ai.job_enrichment.extract_job_metadata",
        return_value=fake_response
    )

    job = Job(
        title="Python Developer",
        company="Amazon",
        source="remoteok",
        url="https://example.com",
        description="Python developer using AWS"
    )

    result = enrich_job(job, cache)

    assert result.ai_tags == ["Python", "AWS"]
    assert result.ai_role == "Backend Developer"
    assert result.ai_seniority == "Junior"

    mock_extract.assert_called_once()

    cached = cache.get("remoteok:https://example.com")

    assert cached is not None
    assert cached.ai_tags == ["Python", "AWS"]
    assert cached.ai_role == "Backend Developer"
    assert cached.ai_seniority == "Junior"