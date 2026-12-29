#!/usr/bin/env python3
"""Pure-Python APT Packages index generator for Static Cydia Repositories.

Replaces `dpkg-scanpackages` without requiring `apt-utils`, so it works
identically on Windows, macOS, Linux, WSL, and GitHub Actions.
"""

from __future__ import annotations

import bz2
import gzip
import hashlib
import io
import os
import sys
import tarfile
from pathlib import Path

AR_MAGIC = b"!<arch>\n"
AR_HEADER_SIZE = 60
AR_FMAG = b"`\n"
OVERRIDDEN_FIELDS = {"filename", "size", "md5sum", "sha1", "sha256"}


def iter_ar_members(data: bytes):
    """Yield (name, payload) pairs from a Unix `ar` archive."""
    if not data.startswith(AR_MAGIC):
        raise ValueError("Not a valid .deb / ar archive (missing !<arch> magic)")

    offset = len(AR_MAGIC)
    total = len(data)

    while offset + AR_HEADER_SIZE <= total:
        header = data[offset : offset + AR_HEADER_SIZE]
        offset += AR_HEADER_SIZE

        if header[58:60] != AR_FMAG:
            raise ValueError(f"Invalid ar member header at offset {offset - AR_HEADER_SIZE}")

        raw_name = header[0:16].decode("ascii", errors="replace")
        size = int(header[48:58].decode("ascii").strip())

        if offset + size > total:
            raise ValueError("Truncated ar member payload")

        payload = data[offset : offset + size]
        offset += size
        if size % 2 == 1 and offset < total:
            offset += 1  # ar members are 2-byte aligned

        if raw_name.startswith("#1/"):
            name_len = int(raw_name[3:].strip())
            name = payload[:name_len].rstrip(b"\x00").decode("utf-8", errors="replace")
            payload = payload[name_len:]
        else:
            name = raw_name.rstrip(" /")

        yield name, payload


def extract_control_from_deb(deb_path: Path) -> str:
    """Extract and decode the Debian `control` file from a `.deb` package."""
    data = deb_path.read_bytes()

    for name, payload in iter_ar_members(data):
        if not name.startswith("control.tar"):
            continue

        if name == "control.tar":
            mode = "r:"
        elif name.endswith(".gz"):
            mode = "r:gz"
        elif name.endswith(".bz2"):
            mode = "r:bz2"
        elif name.endswith(".xz"):
            mode = "r:xz"
        else:
            raise ValueError(f"Unsupported control archive format: {name}")

        with tarfile.open(fileobj=io.BytesIO(payload), mode=mode) as tf:
            for member in tf.getmembers():
                clean_name = member.name.lstrip("./")
                if clean_name == "control" and member.isfile():
                    f = tf.extractfile(member)
                    if f is None:
                        continue
                    return f.read().decode("utf-8", errors="replace")

    raise ValueError(f"No control file found inside {deb_path}")


def normalize_control_stanza(control_text: str) -> str:
    """Normalize line endings and strip fields that we recompute."""
    lines = control_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    kept: list[str] = []
    skip_continuation = False

    for line in lines:
        if not line.strip():
            continue
        if line[0] in (" ", "\t"):
            if not skip_continuation:
                kept.append(line)
            continue

        field_name = line.split(":", 1)[0].strip().lower() if ":" in line else ""
        if field_name in OVERRIDDEN_FIELDS:
            skip_continuation = True
        else:
            skip_continuation = False
            kept.append(line)

    return "\n".join(kept)


def compute_hashes(deb_path: Path) -> dict[str, str | int]:
    """Compute Size, MD5, SHA1, and SHA256 for a `.deb` file."""
    md5 = hashlib.md5()
    sha1 = hashlib.sha1()
    sha256 = hashlib.sha256()
    size = 0

    with deb_path.open("rb") as f:
        while chunk := f.read(65536):
            size += len(chunk)
            md5.update(chunk)
            sha1.update(chunk)
            sha256.update(chunk)

    return {
        "Size": size,
        "MD5sum": md5.hexdigest(),
        "SHA1": sha1.hexdigest(),
        "SHA256": sha256.hexdigest(),
    }


def build_package_entry(deb_path: Path, repo_root: Path) -> str:
    """Build a single APT Packages stanza for a `.deb` file."""
    control = normalize_control_stanza(extract_control_from_deb(deb_path))
    hashes = compute_hashes(deb_path)
    rel_path = deb_path.relative_to(repo_root).as_posix()

    extra_lines = [
        f"Filename: ./{rel_path}",
        f"Size: {hashes['Size']}",
        f"MD5sum: {hashes['MD5sum']}",
        f"SHA1: {hashes['SHA1']}",
        f"SHA256: {hashes['SHA256']}",
    ]
    return f"{control}\n" + "\n".join(extra_lines)


def write_packages_files(repo_root: Path, entries: list[str]) -> None:
    """Write `Packages`, `Packages.gz`, and `Packages.bz2` with LF endings."""
    content = ("\n\n".join(entries) + "\n") if entries else ""
    raw_bytes = content.encode("utf-8")

    packages_path = repo_root / "Packages"
    packages_path.write_bytes(raw_bytes)

    gz_path = repo_root / "Packages.gz"
    with gz_path.open("wb") as raw_f:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw_f, mtime=0) as gz_f:
            gz_f.write(raw_bytes)

    bz2_path = repo_root / "Packages.bz2"
    with bz2_path.open("wb") as bz2_f:
        bz2_f.write(bz2.compress(raw_bytes))


def update_release_checksums(repo_root: Path) -> None:
    """Update MD5Sum, SHA1, and SHA256 sections in `Release` if it exists."""
    release_path = repo_root / "Release"
    if not release_path.is_file():
        return

    raw_text = release_path.read_text(encoding="utf-8", errors="replace")
    lines = raw_text.replace("\r\n", "\n").replace("\r", "\n").split("\n")

    header_lines: list[str] = []
    skip_section = False
    for line in lines:
        if line.startswith(("MD5Sum:", "SHA1:", "SHA256:")):
            skip_section = True
            continue
        if skip_section:
            if line.startswith((" ", "\t")):
                continue
            skip_section = False
        if line.strip() or header_lines:
            header_lines.append(line)

    while header_lines and not header_lines[-1].strip():
        header_lines.pop()

    index_names = ["Packages", "Packages.bz2", "Packages.gz"]
    md5_lines = ["MD5Sum:"]
    sha1_lines = ["SHA1:"]
    sha256_lines = ["SHA256:"]

    for name in index_names:
        data = (repo_root / name).read_bytes()
        size = len(data)
        md5_lines.append(f" {hashlib.md5(data).hexdigest()} {size} {name}")
        sha1_lines.append(f" {hashlib.sha1(data).hexdigest()} {size} {name}")
        sha256_lines.append(f" {hashlib.sha256(data).hexdigest()} {size} {name}")

    new_content = "\n".join(header_lines + md5_lines + sha1_lines + sha256_lines) + "\n"
    release_path.write_bytes(new_content.encode("utf-8"))


def main() -> int:
    repo_root = Path(__file__).resolve().parent
    debs_dir = repo_root / "debs"

    if not debs_dir.is_dir():
        print(f"Error: directory not found: {debs_dir}", file=sys.stderr)
        return 1

    deb_files = sorted(
        (p for p in debs_dir.rglob("*.deb") if p.is_file()),
        key=lambda p: p.relative_to(repo_root).as_posix().lower(),
    )

    entries: list[str] = []
    for deb_path in deb_files:
        try:
            entries.append(build_package_entry(deb_path, repo_root))
            print(f"[OK] {deb_path.relative_to(repo_root).as_posix()}")
        except Exception as exc:
            print(f"[ERROR] Failed to process {deb_path}: {exc}", file=sys.stderr)
            return 1

    write_packages_files(repo_root, entries)
    update_release_checksums(repo_root)
    print(
        f"Generated Packages, Packages.gz, Packages.bz2, and updated Release "
        f"({len(entries)} package(s))."
    )
    return 0


if __name__ == "__main__":
    os.chdir(Path(__file__).resolve().parent)
    raise SystemExit(main())
