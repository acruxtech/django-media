import logging
import multiprocessing
import time
from typing import Optional

from core.loop import start_kafka_loop
from core.kafka_controller import KafkaController


logger = logging.getLogger("media_processor.consumer_manager")


class MediaConsumerManager:
    def __init__(self, processes: int, controller: Optional[KafkaController] = None):
        self.num_processes = processes
        self.controller = controller or KafkaController()
        self.processes = {}
        self.args = {}

    def start_all(self):
        logger.info(f"Starting {self.num_processes} Kafka workers...")
        for i in range(self.num_processes):
            self._start_one(i)

    def _start_one(self, idx: int):
        process_id = f"worker_{idx}"
        args_tuple = (self.controller,)
        p = multiprocessing.Process(target=start_kafka_loop, args=args_tuple)
        p.start()
        self.processes[process_id] = p
        self.args[process_id] = args_tuple
        logger.info(f"Started {process_id} with PID {p.pid}")

    def monitor(self, sleep_seconds: int = 10):
        while True:
            for process_id, p in list(self.processes.items()):
                if not p.is_alive():
                    logger.warning(f"{process_id} (PID {p.pid}) not alive. Exit code: {p.exitcode}")
                    args_to_restart = self.args[process_id]
                    new_p = multiprocessing.Process(target=start_kafka_loop, args=args_to_restart)
                    new_p.start()
                    self.processes[process_id] = new_p
                    logger.info(f"Restarted {process_id} with new PID {new_p.pid}")
            time.sleep(sleep_seconds)

    def run(self):
        self.start_all()
        self.monitor()
