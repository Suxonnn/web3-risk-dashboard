import os

from app import create_app
from app.db import init_db
from app.scheduler import start_scheduler

app = create_app()

if __name__ == "__main__":
    DEBUG = True
    init_db()
    # Dengan debug=True, Flask menjalankan skrip ini dua kali: proses induk (reloader)
    # dan proses anak (WERKZEUG_RUN_MAIN="true") yang melayani request.
    # Scheduler hanya boleh hidup di salah satunya, kalau tidak data tersimpan ganda.
    if not DEBUG or os.environ.get("WERKZEUG_RUN_MAIN") == "true":
        start_scheduler()
    app.run(debug=DEBUG)