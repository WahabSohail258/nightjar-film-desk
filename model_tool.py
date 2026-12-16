"""Prepare the pinned Linux x86-64 model outside the source tree, then serve offline."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import tarfile
import tempfile
from urllib.request import urlopen

FILES = {
    "qwen.gguf": (
        "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/9217f5db79a29953eb74d5343926648285ec7e67/qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
    ),
    "runtime.tar.gz": (
        "https://github.com/ggml-org/llama.cpp/releases/download/b8100/llama-b8100-bin-ubuntu-x64.tar.gz",
        "b3904681289ef2e380f9bbe9649a1ade7944b79ac6b05376bdd4505caaa410cd",
    ),
}


def verify(path, digest):
    with path.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
            raise SystemExit(f"SHA-256 mismatch for {path.name}")
    print(f"Verified {path.name} {digest}", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["prepare", "serve"])
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    root = args.directory.resolve()
    root.mkdir(exist_ok=True, parents=True)
    for name, (url, digest) in FILES.items():
        target = root / name
        if not target.exists() and args.action == "prepare":
            with tempfile.TemporaryDirectory(dir=root) as staging:
                download = Path(staging) / name
                with urlopen(url, timeout=120) as response, download.open("wb") as output:
                    shutil.copyfileobj(response, output)
                verify(download, digest)
                download.replace(target)
        else:
            verify(target, digest)
    if args.action == "prepare":
        with tarfile.open(root / "runtime.tar.gz") as archive:
            archive.extractall(root, filter="data")
        return
    server = root / "llama-b8100" / "llama-server"
    os.execv(server, [
        str(server), "--offline", "--no-webui", "--host", "127.0.0.1", "--port", "18765",
        "-m", str(root / "qwen.gguf"), "--alias", "nightjar-qwen",
        "-c", "2048", "-t", "4", "-ngl", "0", "--parallel", "1",
    ])


if __name__ == "__main__":
    main()
