from fastapi import FastAPI

app = FastAPI(
    title="Tally XML Extractor API",
    description="Tally XML Extractor",
    version="3.0.0"
)

@app.get("/")
def home():
    return {"status": "success", "message": "Tally API is running"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8081)