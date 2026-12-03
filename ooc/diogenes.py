"""Object graph. diogenes reads popper's trace shape and writes nothing upward."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent

NODES = {
    "diogenes": ["channel", "sync", "heartbeat", "views", "fol"],
    "channel": ["HotChannel", "Store", "Item", "Enclosure"],
    "sync": ["GuidCursor", "CategoryRouter", "Reader"],
    "heartbeat": ["HeartbeatPoller", "SilenceWatchdog"],
    "views": ["to_rss", "to_tsv"],
}
