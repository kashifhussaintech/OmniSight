from fastapi import FastAPI

app = FastAPI(
    title="OmniSight API",
    description="AI-Powered Multimodal UI Self-Healing Platform",
    version="0.1.0"
)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "service": "OmniSight Backend"
    }


@app.get("/api/project")
def project_info():
    return {
        "name": "OmniSight",
        "domain": "Multimodal AI & Autonomous RPA",
        "features": [
            "Browser Automation",
            "Self-Healing Locators",
            "DOM Discovery",
            "Visual UI Testing",
            "AI-Powered Analysis"
        ],
        "version": "0.1.0"
    }


@app.post("/api/tests/run")
def run_automation_test():
    from src.browser_service import run_demo_test

    return run_demo_test()
