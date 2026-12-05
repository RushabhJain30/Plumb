from fastapi import FastAPI
app=FastAPI(title="Plumb")
@app.get("/")
def health():
    return {"status": "healthy"}