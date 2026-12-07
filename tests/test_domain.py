from careerpilot.domain import canonical_url, lead_identity, score_lead


def test_canonical_url_preserves_job_id_and_drops_tracking():
    assert canonical_url("HTTPS://Example.TEST/jobs/1/?utm_source=mail&id=7") == "https://example.test/jobs/1?id=7"


def test_identity_uses_provider_id_before_fingerprint():
    assert lead_identity({"provider_id": "A-1", "source_url": "https://example.test/a"}) == "provider:a-1"


def test_score_is_bounded_and_independent_from_send_gate():
    assert score_lead({"skill_match": 80, "geography_match": 80, "eligibility_match": 80, "freshness": 80, "source_confidence": 80}) == 100
