import logging
from threading import Event, Thread

from app.config import settings
from app.events.outbox import process_outbox
from app.events.publisher import EventPublisher

logger = logging.getLogger(__name__)


class OutboxWorker(Thread):
    def __init__(
        self, session_factory, publisher=None, poll_interval=None, batch_size=None,
    ):
        super().__init__(name="outbox-recovery", daemon=True)
        self.session_factory = session_factory
        self.publisher = publisher
        self.poll_interval = (
            settings.outbox_poll_interval_seconds if poll_interval is None else poll_interval
        )
        self.batch_size = settings.outbox_batch_size if batch_size is None else batch_size
        if self.poll_interval <= 0 or self.batch_size <= 0:
            raise ValueError("Outbox polling interval and batch size must be positive.")
        self.stop_event = Event()

    def run(self):
        while not self.stop_event.wait(self.poll_interval):
            try:
                with self.session_factory() as session:
                    process_outbox(
                        session, self.publisher or EventPublisher(max_retries=0),
                        batch_size=self.batch_size,
                    )
            except Exception:
                logger.exception("Outbox recovery cycle failed.")

    def stop(self, timeout=10):
        self.stop_event.set()
        if self.is_alive():
            self.join(timeout=timeout)
