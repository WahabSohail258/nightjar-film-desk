"""Create the two-studio demo registry on the operator's machine."""
import getpass
import hashlib
import json
from pathlib import Path
import sys
import tempfile


def main(directory):
    entries = []
    for studio in ("north", "south"):
        token = getpass.getpass(f"{studio} token: ")
        if not token.isascii() or not token.isprintable() or not token or " " in token:
            sys.exit("Use a nonempty printable ASCII token without spaces.")
        digest = hashlib.sha256(token.encode("ascii")).hexdigest()
        if any(entry["sha256"] == digest for entry in entries):
            sys.exit("Use a different token for each studio.")
        entries.append({
            "studio": studio, "principal": studio + "-clerk",
            "role": "clerk", "sha256": digest,
        })
    with tempfile.NamedTemporaryFile(mode="w", dir=directory, delete=False) as target:
        json.dump({"tokens": entries}, target, indent=2)
    Path(target.name).replace(directory / "identities.json")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python configure.py CONFIG_DIRECTORY")
    main(Path(sys.argv[1]))
