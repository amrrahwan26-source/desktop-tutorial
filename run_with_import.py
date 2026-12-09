"""Starts the existing app UNCHANGED and plugs the import add-on into it.
Run:  python run_with_import.py     (instead of: python -m backend.app)
Import page: http://localhost:5000/import.html
"""
import os
from backend.models import imports as _import_models   # registers the 2 new tables before create_all()
from backend.app import create_app
from backend.routes.imports import register_imports

app = create_app()
register_imports(app)

if __name__ == "__main__":
    app.run(port=int(os.getenv("PORT", "5000")))
