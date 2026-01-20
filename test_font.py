from fastapi import FastAPI
from fastapi.responses import FileResponse

app = FastAPI()


@app.get("/test-font")
async def test_font():
    return FileResponse("Monocraft.ttf", media_type="font/ttf")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
