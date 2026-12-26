"""Run project checks only against an explicitly named PostgreSQL test database."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

url = os.environ.get("JOBRENIX_TEST_DATABASE_URL", "")
parsed = urlsplit(url)
name = parsed.path.lstrip("/")
if parsed.scheme not in {"postgresql", "postgresql+psycopg"} or not name.startswith("jobrenix_spec_") or parsed.query:
    sys.exit("Defina JOBRENIX_TEST_DATABASE_URL para um banco PostgreSQL exclusivo jobrenix_spec_*.")
if not name.replace("_", "").isalnum():
    sys.exit("Nome de banco de teste inválido.")
mode = sys.argv[1] if len(sys.argv) > 1 else ""
python = str(Path(".venv/bin/python").absolute())
with tempfile.TemporaryDirectory(prefix="jobrenix-spec-") as workspace:
    env = {
        **os.environ,
        "DATABASE_URL": url,
        "WORKSPACE_ROOT": workspace,
        "JOB_SERVICE_DATABASE_URL": parsed._replace(path=f"/{name}_jobs").geturl(),
        "LLM_PROVIDER": "mock",
        "EMBEDDING_PROVIDER": "hash",
        "GROQ_API_KEY": "",
        "TAVILY_API_KEY": "",
        "JOOBLE_API_KEY": "",
        "SERPAPI_API_KEY": "",
    }
    commands = {
        "test": [[python, "-m", "pytest", "-vv", *sys.argv[2:]]],
        "build": [
            [python, "-m", "pytest", "-q"],
            [python, "-m", "mypy"],
            [python, "-m", "mypy", "services/job_service"],
            [python, "-m", "ruff", "check", "src", "services/job_service", "tests"],
        ],
    }
    if mode not in commands:
        sys.exit("Use test <seletor pytest> ou build.")
    for command in commands[mode]:
        subprocess.run(command, env=env, check=True)
