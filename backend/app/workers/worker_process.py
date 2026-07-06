import logging
import uuid
import time
import threading
from concurrent.futures import ThreadPoolExecutor

from app.database import SessionLocal
from app.services.job_service import JobService
from app.services.worker_service import WorkerService
from app.schemas.worker import WorkerRegister, WorkerHeartbeatRequest
from app.models.job_execution import JobExecution
from app.models.enums import JobStatus
from app.config import settings

logger = logging.getLogger(__name__)


class WorkerProcess:
    def __init__(self, name: str, concurrency: int):
        self.name = name
        self.concurrency = concurrency
        self.worker_id = None
        self.running = False
        self.executor = ThreadPoolExecutor(max_workers=self.concurrency)
        self.active_jobs = 0
        self.lock = threading.Lock()

    def start(self):
        self.running = True
        self._register()
        
        # Start heartbeat thread
        hb_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        hb_thread.start()

        logger.info(f"Worker {self.name} ({self.worker_id}) started with concurrency {self.concurrency}")
        
        # Main fetch loop
        while self.running:
            with self.lock:
                available_slots = self.concurrency - self.active_jobs
                
            if available_slots > 0:
                jobs = self._fetch_jobs(available_slots)
                for job in jobs:
                    with self.lock:
                        self.active_jobs += 1
                    self.executor.submit(self._process_job, job)
            
            # Prevent tight spinning if no jobs
            time.sleep(1.0)

    def stop(self):
        self.running = False
        self.executor.shutdown(wait=True)
        self._deregister()

    def _register(self):
        with SessionLocal() as db:
            req = WorkerRegister(name=self.name, concurrency=self.concurrency)
            w = WorkerService.register_worker(db, req)
            self.worker_id = w.id

    def _deregister(self):
        if self.worker_id:
            with SessionLocal() as db:
                try:
                    WorkerService.deregister_worker(db, str(self.worker_id))
                    logger.info(f"Worker {self.name} deregistered.")
                except Exception as e:
                    logger.error(f"Error deregistering worker: {e}")

    def _heartbeat_loop(self):
        while self.running:
            time.sleep(15)  # heartbeat every 15s
            if self.worker_id:
                try:
                    with SessionLocal() as db:
                        req = WorkerHeartbeatRequest(load=self.active_jobs)
                        WorkerService.heartbeat(db, str(self.worker_id), req)
                except Exception as e:
                    logger.error(f"Heartbeat failed: {e}")

    def _fetch_jobs(self, limit: int):
        try:
            with SessionLocal() as db:
                jobs = JobService.claim_jobs(db, self.worker_id, limit)
                return jobs
        except Exception as e:
            logger.error(f"Fetch jobs error: {e}")
            return []

    def _process_job(self, job):
        logger.info(f"Processing job {job.id}")
        execution_id = uuid.uuid4()
        
        with SessionLocal() as db:
            # Create execution record
            execution = JobExecution(
                id=execution_id,
                job_id=job.id,
                worker_id=self.worker_id,
                attempt_number=job.attempt_number,
                status=JobStatus.running,
            )
            db.add(execution)
            db.commit()
            
            JobService.start_job(db, str(job.id), self.worker_id, execution_id)
        
        # --- EXECUTE PAYLOAD ---
        try:
            # Simulate work for demo purposes based on payload
            sleep_time = job.payload.get("sleep", 1)
            if job.payload.get("fail"):
                raise Exception("Simulated job failure requested via payload")
            
            time.sleep(min(sleep_time, 10))  # sleep max 10s
            
            with SessionLocal() as db:
                JobService.complete_job(db, str(job.id), str(execution_id), str(self.worker_id))
            logger.info(f"Job {job.id} completed successfully")
        except Exception as e:
            logger.error(f"Job {job.id} failed: {e}")
            with SessionLocal() as db:
                JobService.fail_job(db, str(job.id), str(execution_id), str(self.worker_id), str(e))
        finally:
            with self.lock:
                self.active_jobs -= 1
