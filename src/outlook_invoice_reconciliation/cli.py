from __future__ import annotations

import argparse
import json
from pathlib import Path

from .models import AttachmentKind, AttachmentSource
from .recursive_scan import RecursiveAttachmentScanner


def main() -> None:
    parser = argparse.ArgumentParser(description="Inspect Outlook attachment candidates offline.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    inspect_parser = subparsers.add_parser("inspect-file")
    inspect_parser.add_argument("path", type=Path)
    args = parser.parse_args()

    if args.command == "inspect-file":
        content = args.path.read_bytes()
        source = AttachmentSource(
            message_id="offline",
            attachment_id="offline-1",
            original_filename=args.path.name,
            declared_mime_type=None,
            declared_size=len(content),
            attachment_kind=AttachmentKind.FILE,
            is_inline=False,
        )
        results = RecursiveAttachmentScanner().scan(source, content)
        print(json.dumps([item.metadata.as_dict() for item in results], indent=2))


if __name__ == "__main__":
    main()

