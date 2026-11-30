from fastapi import FastAPI

app = FastAPI(title="ONMT IA Touriste")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
