import os
import signal
import threading
import sys
import logging

from app.workers.worker_process import WorkerProcess
from app.workers.scheduler import SchedulerProcess
from app.config import settings

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)
logger = logging.getLogger(__name__)

def main():
    worker_name = os.getenv("WORKER_NAME", "worker-1")
    concurrency = int(os.getenv("WORKER_CONCURRENCY", "4"))
    
    worker = WorkerProcess(name=worker_name, concurrency=concurrency)
    scheduler = SchedulerProcess()
    
    def handle_sigterm(signum, frame):
        logger.info("Received termination signal, shutting down gracefully...")
        worker.stop()
        scheduler.stop()
        sys.exit(0)
        
    signal.signal(signal.SIGINT, handle_sigterm)
    signal.signal(signal.SIGTERM, handle_sigterm)
    
    # Run scheduler in background thread
    sched_thread = threading.Thread(target=scheduler.run, daemon=True)
    sched_thread.start()
    
    # Run worker in main thread (blocks)
    try:
        worker.start()
    except KeyboardInterrupt:
        handle_sigterm(None, None)

if __name__ == "__main__":
    main()
