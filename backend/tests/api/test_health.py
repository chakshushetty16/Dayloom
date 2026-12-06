async def test_health_without_database_configuration_is_healthy(client):
    response = await client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "healthy",
        "database": "not_configured",
        "service": "dayloom-backend",
    }


async def test_api_router_is_versioned_and_registers_domains(client):
    paths = (await client.get("/openapi.json")).json()["paths"]

    assert "/api/v1/health" in paths
    assert "/api/v1/auth/google" in paths
    assert "/api/v1/users/me" in paths
    assert "/api/v1/media/uploads" in paths
    assert "/api/v1/memories/collections" in paths
    assert "/api/v1/stories" in paths
    assert "/api/v1/studio/templates" in paths
    assert "/api/v1/jobs/{job_id}" in paths


async def test_deferred_auth_route_is_explicitly_not_implemented(client):
    response = await client.get("/api/v1/auth/google")

    assert response.status_code == 501
    assert response.json()["error"]["code"] == "http_error"
