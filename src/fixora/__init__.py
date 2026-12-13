def main() -> None:
    """Start the local Fixora API."""
    import uvicorn

    uvicorn.run("fixora.main:app", host="127.0.0.1", port=8000)
