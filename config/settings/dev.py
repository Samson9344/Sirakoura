from pathlib import Path

from config.env import load_env_file

load_env_file(Path(__file__).resolve().parents[2] / ".env")

from .base import *  # noqa: E402,F403

DEBUG = True
