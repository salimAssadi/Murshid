"""Shared pytest fixtures / env for Murshid tests."""

import os
import tempfile

# Must run before app settings are cached by any test module.
os.environ["UPLOAD_DIR"] = tempfile.mkdtemp(prefix="murshid-test-uploads-")
os.environ["LLM_MOCK_MODE"] = "true"
os.environ["AGENT_CHECKPOINT_BACKEND"] = "memory"

from app.core.config import get_settings

get_settings.cache_clear()
