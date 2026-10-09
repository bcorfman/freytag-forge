"""Score the 2C reveal groups in knowledge.yaml with the real matcher."""

import sys
from pathlib import Path

import yaml

from storygame.runtime.candidate_matcher import _matches_all

K = yaml.safe_load(Path("data/stories/continuity-initiative/knowledge.yaml").read_text(encoding="utf-8"))
items = K["knowledge"] if isinstance(K, dict) else K
G = {
    it["id"].removeprefix("k_sl_2c_"): tuple(tuple(group) for group in it.get("action_evidence", []))
    for it in items
    if str(it.get("id", "")).startswith("k_sl_2c_") and it.get("action_evidence")
}
assert {"a_r1", "a_r2", "b_r1", "b_r2", "c_r1", "c_r2", "d_r1", "d_r2"} <= set(G), sorted(G)

CASES = {
    "Secure the copied JANUS files.": {"c_r1"},
    "Finish copying the JANUS files to my portable drive.": {"c_r1"},
    "Copy the JANUS evidence to my laptop.": {"c_r1"},
    "Verify my portable drive.": {"c_r1"},
    "Check the copied files.": {"c_r1"},
    "Trace Josephine's transfer order.": {"b_r1"},
    "Identify Josephine's transfer destination.": {"b_r1"},
    "Locate Josephine's transfer carts.": {"b_r1"},
    "Review Preston's contingency plan.": {"b_r1"},
    "Examine my copied JANUS records.": {"c_r1"},
    "Analyze my copied JANUS records.": {"c_r1"},
    "Open Preston's Project Purge files.": {"b_r1"},
    "Read Preston's Project Purge files.": {"b_r1"},
    "Read Preston's command record.": {"b_r1"},
    "Search the command records for Preston.": {"b_r1"},
    "Find Josephine's transfer schedule on the archive terminals.": {"b_r1"},
    "Read the transfer orders.": {"b_r1"},
    "Open Josephine's message on my laptop.": {"d_r1"},
    "Read Josephine's decrypted message.": {"d_r1"},
    "Broadcast my JANUS evidence.": {"c_r2"},
    "Broadcast my JANUS evidence publicly.": {"c_r2"},
    "Send the JANUS evidence now.": {"c_r2"},
    "Read Josephine's safe-house message on my portable drive.": {"c_r1", "d_r1"},
    "Check my USB drive's transfer status.": {"c_r1"},
    "Eject my USB drive.": {"c_r1"},
    "Monitor the JANUS evidence transfer.": {"c_r1"},
    "Copy the command records to my laptop.": set(),
    "Examine the cryptic message on my laptop.": {"d_r1"},
    "Decrypt the encrypted transfer messages.": {"d_r1"},
    "Read the decrypted transfer messages.": {"d_r1"},
    "Follow the maintenance trace through the ventilation shaft.": {"d_r2"},
    "Trace the maintenance line to Josephine's detention level.": {"d_r2"},
    "Argue with Daniel about sending the proof.": {"c_r2"},
    "Follow the service corridor.": set(),
    "Search Josephine's holding block.": set(),
    "Follow Josephine's maintenance access route into her holding block.": set(),
    "Enter Josephine's holding block.": set(),
    "Follow Daniel to the lower levels.": set(),
    "Open the Detention Level 3 door.": set(),
    "Enter the ventilation shaft.": set(),
    "Search the maintenance network for Josephine.": set(),
    "Examine the maintenance network screens.": set(),
}

bad = 0
for command, expected in CASES.items():
    matched = {suffix for suffix, groups in G.items() if _matches_all(groups, command)}
    if matched != expected:
        bad += 1
        print(f"FAIL: {command!r} expected {sorted(expected)}, matched {sorted(matched)}")

print(f"{len(CASES) - bad}/{len(CASES)} correct")
sys.exit(1 if bad else 0)
