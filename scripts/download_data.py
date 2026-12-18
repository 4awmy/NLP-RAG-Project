"""Download and stage the sources declared in data/sources.json."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import httpx


REPO_ROOT = Path(__file__).resolve().parents[1]
SOURCES_PATH = REPO_ROOT / "data" / "sources.json"
RAW_DIR = REPO_ROOT / "data" / "raw"
SOURCE_TYPES = {"pdf", "git-md", "local-md"}
DOC_TYPES = {"book", "explanation", "guideline", "problem"}
REQUIRED_FIELDS = {"id", "title", "url", "licence", "type", "doc_type"}


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for chunk in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _timestamp() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def load_sources(path: Path = SOURCES_PATH) -> list[dict[str, Any]]:
    """Load and validate the source manifest."""
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, list):
        raise ValueError(f"{path} must contain a JSON list of sources")

    sources = []
    seen_ids = set()
    for index, source in enumerate(manifest):
        if not isinstance(source, dict):
            raise ValueError(f"Source at index {index} must be a JSON object")
        missing = REQUIRED_FIELDS - source.keys()
        if missing:
            raise ValueError(f"Source at index {index} is missing: {', '.join(sorted(missing))}")

        source_id = source["id"]
        if not isinstance(source_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", source_id):
            raise ValueError(f"Invalid source id at index {index}: {source_id!r}")
        if source_id in seen_ids:
            raise ValueError(f"Duplicate source id: {source_id}")
        seen_ids.add(source_id)

        if source["type"] not in SOURCE_TYPES:
            raise ValueError(f"Unsupported source type for {source_id}: {source['type']!r}")
        if source["doc_type"] not in DOC_TYPES:
            raise ValueError(f"Unsupported document type for {source_id}: {source['doc_type']!r}")
        if "include" in source:
            include = source["include"]
            if source["type"] != "git-md" or not isinstance(include, list) or not include:
                raise ValueError(f"include for {source_id} must be a non-empty list on a git-md source")
            if any(
                not isinstance(pattern, str)
                or not pattern
                or Path(pattern).is_absolute()
                or ".." in Path(pattern).parts
                for pattern in include
            ):
                raise ValueError(f"include for {source_id} must contain safe relative glob patterns")
        if not all(isinstance(source[field], str) and source[field] for field in ("title", "url", "licence")):
            raise ValueError(f"Source {source_id} must have non-empty title, url, and licence")
        if source["type"] == "pdf":
            skip_pages = source.get("skip_pages", [])
            if not isinstance(skip_pages, list) or any(
                not isinstance(page, int) or page < 1 for page in skip_pages
            ):
                raise ValueError(f"skip_pages for {source_id} must be a list of positive page numbers")

        sources.append(source)
    return sources


def _read_previous_manifest(path: Path) -> dict[str, dict[str, Any]]:
    if not path.exists():
        return {}
    manifest = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(manifest, dict) or not isinstance(manifest.get("files"), list):
        raise ValueError(f"Invalid download manifest: {path}")
    return {
        record["path"]: record
        for record in manifest["files"]
        if isinstance(record, dict) and isinstance(record.get("path"), str)
    }


def _record_file(
    source_id: str,
    file_path: Path,
    raw_dir: Path,
    previous: dict[str, dict[str, Any]],
) -> dict[str, str]:
    relative_path = file_path.relative_to(raw_dir).as_posix()
    digest = _sha256(file_path)
    old_record = previous.get(relative_path, {})
    downloaded_at = (
        old_record["downloaded_at"]
        if old_record.get("sha256") == digest and "downloaded_at" in old_record
        else _timestamp()
    )
    return {
        "source_id": source_id,
        "path": relative_path,
        "sha256": digest,
        "downloaded_at": downloaded_at,
    }


def _download_pdf(
    source: dict[str, Any],
    destination: Path,
    client: httpx.Client,
    previous: dict[str, dict[str, Any]],
    raw_dir: Path,
) -> dict[str, str]:
    previous_record = previous.get(destination.relative_to(raw_dir).as_posix(), {})
    if destination.is_file() and previous_record.get("sha256") == _sha256(destination):
        return _record_file(source["id"], destination, raw_dir, previous)

    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with client.stream("GET", source["url"]) as response:
            response.raise_for_status()
            with tempfile.NamedTemporaryFile(
                mode="wb", dir=destination.parent, prefix=f".{destination.name}.", delete=False
            ) as output_file:
                temporary_path = Path(output_file.name)
                for chunk in response.iter_bytes():
                    output_file.write(chunk)
        os.replace(temporary_path, destination)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()
    return _record_file(source["id"], destination, raw_dir, previous)


def _copy_markdown_files(
    source_id: str,
    markdown_files: list[tuple[Path, Path]],
    raw_dir: Path,
    previous: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    records = []
    for source_path, relative_path in markdown_files:
        destination = raw_dir / source_id / relative_path
        destination.parent.mkdir(parents=True, exist_ok=True)
        source_digest = _sha256(source_path)
        if not destination.is_file() or _sha256(destination) != source_digest:
            temporary_path: Path | None = None
            try:
                with tempfile.NamedTemporaryFile(
                    mode="wb", dir=destination.parent, prefix=f".{destination.name}.", delete=False
                ) as output_file:
                    temporary_path = Path(output_file.name)
                    with source_path.open("rb") as input_file:
                        shutil.copyfileobj(input_file, output_file)
                os.replace(temporary_path, destination)
            finally:
                if temporary_path is not None and temporary_path.exists():
                    temporary_path.unlink()
        records.append(_record_file(source_id, destination, raw_dir, previous))
    return records


def _download_git_markdown(
    source: dict[str, Any],
    raw_dir: Path,
    previous: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    with tempfile.TemporaryDirectory(prefix=f"rag-{source['id']}-") as temporary_dir:
        repository_dir = Path(temporary_dir) / "repository"
        subprocess.run(
            ["git", "clone", "--depth", "1", source["url"], str(repository_dir)],
            check=True,
            capture_output=True,
            text=True,
        )
        include_patterns = source.get("include", ["**/*.md"])
        markdown_files_by_path = {
            path.relative_to(repository_dir): path
            for pattern in include_patterns
            for path in repository_dir.glob(pattern)
            if path.is_file()
            and path.suffix.lower() == ".md"
            and ".git" not in path.relative_to(repository_dir).parts
        }
        markdown_files = [
            (path, relative_path)
            for relative_path, path in sorted(markdown_files_by_path.items())
        ]
        if not markdown_files:
            raise ValueError(f"Git source {source['id']} has no Markdown files matching its include patterns")
        selected_paths = {
            (Path(source["id"]) / relative_path).as_posix()
            for _, relative_path in markdown_files
        }
        source_root = (raw_dir / source["id"]).resolve()
        for old_path, record in previous.items():
            if (
                record.get("source_id") == source["id"]
                and old_path.startswith(f"{source['id']}/")
                and old_path not in selected_paths
            ):
                stale_file = (raw_dir / Path(old_path)).resolve()
                if stale_file.is_relative_to(source_root) and stale_file.is_file():
                    stale_file.unlink()
        return _copy_markdown_files(source["id"], markdown_files, raw_dir, previous)


def _copy_local_markdown(
    source: dict[str, Any],
    repo_root: Path,
    raw_dir: Path,
    previous: dict[str, dict[str, Any]],
) -> list[dict[str, str]]:
    source_path = (repo_root / source["url"]).resolve()
    if not source_path.is_relative_to(repo_root.resolve()):
        raise ValueError(f"Local Markdown source {source['id']} must stay inside the repository")
    if source_path.is_file():
        markdown_files = [(source_path, Path(source_path.name))]
    elif source_path.is_dir():
        markdown_files = [
            (path, path.relative_to(source_path))
            for path in sorted(source_path.rglob("*.md"))
        ]
    else:
        raise FileNotFoundError(f"Local Markdown source does not exist: {source_path}")
    if not markdown_files:
        raise ValueError(f"Local source {source['id']} contains no Markdown files")
    return _copy_markdown_files(source["id"], markdown_files, raw_dir, previous)


def _write_download_manifest(path: Path, records: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.",
            delete=False
        ) as manifest_file:
            temporary_path = Path(manifest_file.name)
            json.dump({"files": records}, manifest_file, indent=2)
            manifest_file.write("\n")
        os.replace(temporary_path, path)
    finally:
        if temporary_path is not None and temporary_path.exists():
            temporary_path.unlink()


def download_sources(
    sources_path: Path = SOURCES_PATH,
    raw_dir: Path = RAW_DIR,
    repo_root: Path = REPO_ROOT,
    client: httpx.Client | None = None,
) -> list[dict[str, str]]:
    """Download manifest sources, excluding problem documents from the knowledge base."""
    sources = load_sources(sources_path)
    download_manifest_path = raw_dir / "MANIFEST.json"
    previous = _read_previous_manifest(download_manifest_path)
    raw_dir.mkdir(parents=True, exist_ok=True)
    owns_client = client is None
    if client is None:
        client = httpx.Client(
            follow_redirects=True,
            timeout=httpx.Timeout(connect=30.0, read=600.0, write=60.0, pool=60.0),
        )

    records = []
    try:
        for source in sources:
            if source["doc_type"] == "problem":
                print(f"Skipping problem source {source['id']} (excluded from the knowledge base).")
                continue
            if source["type"] == "pdf":
                destination = raw_dir / source["id"] / f"{source['id']}.pdf"
                records.append(_download_pdf(source, destination, client, previous, raw_dir))
            elif source["type"] == "git-md":
                records.extend(_download_git_markdown(source, raw_dir, previous))
            else:
                records.extend(_copy_local_markdown(source, repo_root, raw_dir, previous))
            _write_download_manifest(download_manifest_path, records)
    finally:
        if owns_client:
            client.close()

    return records


def main() -> None:
    records = download_sources()
    print(f"Recorded {len(records)} source files in {RAW_DIR / 'MANIFEST.json'}")


if __name__ == "__main__":
    main()
