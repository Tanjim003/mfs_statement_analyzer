from fastapi import FastAPI
from app.api.statements import router as statement_router

app = FastAPI (
    title="Statement Analyzer",
    version="1.0.0"
)

@app.get("/health")
def health():
        return {
            "status":"up"
        }

app.include_router(statement_router)