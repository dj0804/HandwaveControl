# CURSOR-PATCH: Debug helpers for diagnosing UI freezes
"""Non-invasive debug helpers for thread monitoring."""

import threading
import traceback
import logging
import time
import sys
from typing import Optional

def dump_stacks(logger: Optional[logging.Logger] = None):
    """CURSOR-PATCH: Dump stack traces of all threads."""
    if logger is None:
        logger = logging.getLogger('debug')
    
    logger.info("=" * 60)
    logger.info("THREAD STACK DUMP")
    logger.info("=" * 60)
    
    try:
        current_frames = sys._current_frames()
        for thread_id, frame in current_frames.items():
            thread = None
            for t in threading.enumerate():
                if t.ident == thread_id:
                    thread = t
                    break
            
            thread_name = thread.name if thread else f"Thread-{thread_id}"
            is_daemon = thread.daemon if thread else False
            is_alive = thread.is_alive() if thread else False
            logger.info(f"\nThread: {thread_name} (ID: {thread_id}, Daemon: {is_daemon}, Alive: {is_alive})")
            logger.info("Stack trace:")
            for line in traceback.format_stack(frame):
                logger.info(f"  {line.rstrip()}")
    except Exception as e:
        logger.error(f"Error dumping stacks: {e}", exc_info=True)
    
    logger.info("=" * 60)

def heartbeat_mainloop(interval: float = 2.0, logger: Optional[logging.Logger] = None):
    """CURSOR-PATCH: Heartbeat thread to monitor main thread responsiveness."""
    if logger is None:
        logger = logging.getLogger('debug')
    
    def heartbeat():
        count = 0
        while True:
            time.sleep(interval)
            count += 1
            logger.info(f"[HEARTBEAT] Main loop alive (count: {count}, interval: {interval}s)")
    
    thread = threading.Thread(target=heartbeat, daemon=True, name="Heartbeat")
    thread.start()
    logger.info(f"[HEARTBEAT] Started (interval: {interval}s)")
    return thread

