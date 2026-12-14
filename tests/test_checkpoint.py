from pathlib import Path

from outlook_invoice_reconciliation.checkpoint import Checkpoint, CheckpointStore


def test_checkpoint_round_trip(tmp_path: Path):
    store = CheckpointStore(tmp_path / "checkpoint.json")
    expected = Checkpoint(
        next_link="https://graph.microsoft.com/v1.0/next",
        messages_seen=100,
        attachments_seen=250,
        last_message_id="message-100",
    )

    store.save(expected)

    assert store.load() == expected

