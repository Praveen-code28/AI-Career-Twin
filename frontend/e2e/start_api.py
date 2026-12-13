from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

project_root = Path(__file__).resolve().parents[2]
test_data_dir = Path(os.environ["CAREERTWIN_E2E_DATA_DIR"]).resolve()
if test_data_dir.parent != Path(tempfile.gettempdir()).resolve() or not test_data_dir.name.startswith(
    "careertwin-e2e-"
):
    raise RuntimeError("The E2E database must use the dedicated temporary directory.")

os.environ.update(
    {
        "CARREERTWIN_ENVIRONMENT": "testing",
        "CARREERTWIN_DATA_DIR": str(test_data_dir),
        "CARREERTWIN_DATABASE_PATH": str(test_data_dir / "careertwin.db"),
        "CARREERTWIN_DATABASE_URL": f"sqlite+aiosqlite:///{test_data_dir / 'careertwin.db'}",
        "CARREERTWIN_CHECKPOINT_PATH": str(test_data_dir / "checkpoints.db"),
        "CARREERTWIN_JWT_SECRET_KEY": "e2e-only-secret-key-never-used-outside-tests",
        "CARREERTWIN_ADAPTION_ENABLED": "false",
        "CARREERTWIN_ADAPTION_API_KEY": "",
        "CARREERTWIN_OLLAMA_BASE_URL": "http://127.0.0.1:9",
        "CARREERTWIN_CLOUD_CONSENT_DEFAULT": "false",
    }
)

os.chdir(project_root)
sys.path.insert(0, str(project_root))

import uvicorn  # noqa: E402
from app.config import Settings  # noqa: E402
from app.main import create_app  # noqa: E402

uvicorn.run(create_app(Settings()), host="127.0.0.1", port=8123, log_level="warning")
