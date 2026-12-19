import multiprocessing
import os

bind = f"0.0.0.0:{os.environ.get('PORT', '5000')}"
workers = int(os.environ.get("WEB_CONCURRENCY", min(4, multiprocessing.cpu_count() * 2 + 1)))
threads = int(os.environ.get("THREADS", 4))
worker_class = "gthread"
timeout = 60
preload_app = True      # load the model once, share memory with workers
accesslog = "-"
