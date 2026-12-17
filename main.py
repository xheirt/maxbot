"""Run locally: python main.py"""
import uvicorn
from bot.app import app

if __name__ == "__main__":
    uvicorn.run("bot.app:app", host="0.0.0.0", port=8000, reload=False)
