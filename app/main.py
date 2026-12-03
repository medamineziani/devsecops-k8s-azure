"""secure-api: small HTTP service used to demonstrate a DevSecOps delivery chain.

The service reads one secret (API_TOKEN) from its environment. In Kubernetes the
value comes from a Secret (in AKS: Azure Key Vault through the Secrets Store CSI
driver). The secret is never returned by any endpoint.
"""
import hmac
import os

from fastapi import FastAPI, Header, HTTPException, Response, status

APP_VERSION = os.getenv("APP_VERSION", "dev")
APP_ENV = os.getenv("APP_ENV", "local")

app = FastAPI(title="secure-api", version=APP_VERSION, docs_url=None, redoc_url=None)


@app.get("/health")
def health() -> dict:
    """Liveness: the process is up."""
    return {"status": "ok"}


@app.get("/ready")
def ready(response: Response) -> dict:
    """Readiness: only ready once the secret has been injected."""
    if not os.getenv("API_TOKEN"):
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        return {"ready": False, "reason": "API_TOKEN not configured"}
    return {"ready": True}


@app.get("/api/info")
def info() -> dict:
    """Public metadata. Never includes the secret."""
    return {"service": "secure-api", "version": APP_VERSION, "environment": APP_ENV}


@app.get("/api/protected")
def protected(authorization: str = Header(default="")) -> dict:
    """Requires 'Authorization: Bearer <API_TOKEN>'. Constant-time comparison."""
    expected = os.getenv("API_TOKEN", "")
    scheme, _, token = authorization.partition(" ")
    if not expected or scheme.lower() != "bearer" or not hmac.compare_digest(token, expected):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="unauthorized")
    return {"message": "access granted"}
