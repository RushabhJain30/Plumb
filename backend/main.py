from fastapi import FastAPI
app=FastAPI(title="Plumb")
@app.get("/health")
def health():
    return {"status": "healthy"}