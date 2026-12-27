"""The module uvicorn loads (`app.main:app`) exists."""

from fastapi import FastAPI


def test_uvicorn_finds_the_app():
    from app.main import app

    assert isinstance(app, FastAPI)
