import hashlib
import importlib.util
import json
import subprocess
from pathlib import Path

import httpx
import pytest

_DOWNLOAD_DATA_PATH = Path(__file__).resolve().parents[1] / "scripts" / "download_data.py"
_DOWNLOAD_DATA_SPEC = importlib.util.spec_from_file_location("download_data", _DOWNLOAD_DATA_PATH)
if _DOWNLOAD_DATA_SPEC is None or _DOWNLOAD_DATA_SPEC.loader is None:
    raise ImportError(f"Cannot load downloader module at {_DOWNLOAD_DATA_PATH}")
_DOWNLOAD_DATA_MODULE = importlib.util.module_from_spec(_DOWNLOAD_DATA_SPEC)
_DOWNLOAD_DATA_SPEC.loader.exec_module(_DOWNLOAD_DATA_MODULE)
download_sources = _DOWNLOAD_DATA_MODULE.download_sources


def _write_sources(path: Path, sources: list[dict[str, object]]) -> None:
    path.write_text(json.dumps(sources), encoding="utf-8")


def test_pdf_download_records_hash_skips_unchanged_file_and_excludes_problems(tmp_path):
    source_manifest = tmp_path / "sources.json"
    raw_dir = tmp_path / "raw"
    pdf_source = {
        "id": "book",
        "title": "Example book",
        "url": "https://example.test/book.pdf",
        "licence": "CC BY",
        "type": "pdf",
        "doc_type": "book",
        "skip_pages": [],
    }
    problem_source = {
        "id": "problems",
        "title": "Project problems",
        "url": "local/problems",
        "licence": "Ours",
        "type": "local-md",
        "doc_type": "problem",
    }
    _write_sources(source_manifest, [pdf_source, problem_source])
    pdf_bytes = b"%PDF-1.7 sample"
    request_count = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal request_count
        request_count += 1
        return httpx.Response(200, content=pdf_bytes, request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        records = download_sources(source_manifest, raw_dir, tmp_path, client)
    pdf_path = raw_dir / "book" / "book.pdf"
    assert pdf_path.read_bytes() == pdf_bytes
    assert records == [
        {
            "source_id": "book",
            "path": "book/book.pdf",
            "sha256": hashlib.sha256(pdf_bytes).hexdigest(),
            "downloaded_at": records[0]["downloaded_at"],
        }
    ]
    assert request_count == 1
    assert not (raw_dir / "problems").exists()
    stored_manifest = json.loads((raw_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    assert stored_manifest["files"] == records

    def unexpected_request(request: httpx.Request) -> httpx.Response:
        raise AssertionError(f"Unchanged PDF should not be requested again: {request.url}")

    with httpx.Client(transport=httpx.MockTransport(unexpected_request)) as client:
        second_records = download_sources(source_manifest, raw_dir, tmp_path, client)
    assert second_records == records


def test_git_markdown_download_copies_markdown_only(tmp_path):
    repository = tmp_path / "source-repo"
    repository.mkdir()
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True, text=True)
    subprocess.run(
        ["git", "-C", str(repository), "config", "user.name", "Test"],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "-C", str(repository), "config", "user.email", "test@example.com"],
        check=True,
        capture_output=True,
        text=True,
    )
    (repository / "article.md").write_text("# Article\n", encoding="utf-8")
    (repository / "articles").mkdir()
    (repository / "articles" / "selected.md").write_text("# Selected\n", encoding="utf-8")
    (repository / "ignore.txt").write_text("not Markdown\n", encoding="utf-8")
    subprocess.run(
        ["git", "-C", str(repository), "add", "."],
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        ["git", "-C", str(repository), "commit", "-m", "Add source fixture"],
        check=True,
        capture_output=True,
        text=True,
    )

    source_manifest = tmp_path / "sources.json"
    raw_dir = tmp_path / "raw"
    stale_file = raw_dir / "docs" / "article.md"
    stale_file.parent.mkdir(parents=True)
    stale_file.write_text("# Old article\n", encoding="utf-8")
    (raw_dir / "MANIFEST.json").write_text(
        json.dumps(
            {
                "files": [
                    {
                        "source_id": "docs",
                        "path": "docs/article.md",
                        "sha256": hashlib.sha256(stale_file.read_bytes()).hexdigest(),
                        "downloaded_at": "2025-01-01T00:00:00Z",
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    _write_sources(
        source_manifest,
        [
            {
                "id": "docs",
                "title": "Example docs",
                "url": str(repository),
                "licence": "CC BY",
                "type": "git-md",
                "doc_type": "explanation",
                "include": ["articles/*.md"],
            }
        ],
    )
    records = download_sources(source_manifest, raw_dir, tmp_path)

    assert len(records) == 1
    assert (raw_dir / "docs" / "articles" / "selected.md").read_text(encoding="utf-8") == "# Selected\n"
    assert not stale_file.exists()
    assert not (raw_dir / "docs" / "ignore.txt").exists()


def test_completed_source_is_recorded_if_a_later_source_fails(tmp_path):
    source_manifest = tmp_path / "sources.json"
    raw_dir = tmp_path / "raw"
    sources = [
        {
            "id": "first",
            "title": "First book",
            "url": "https://example.test/first.pdf",
            "licence": "CC BY",
            "type": "pdf",
            "doc_type": "book",
        },
        {
            "id": "second",
            "title": "Second book",
            "url": "https://example.test/second.pdf",
            "licence": "CC BY",
            "type": "pdf",
            "doc_type": "book",
        },
    ]
    _write_sources(source_manifest, sources)

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/first.pdf":
            return httpx.Response(200, content=b"%PDF-first", request=request)
        raise httpx.ConnectError("second source unavailable", request=request)

    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.ConnectError):
            download_sources(source_manifest, raw_dir, tmp_path, client)

    manifest = json.loads((raw_dir / "MANIFEST.json").read_text(encoding="utf-8"))
    assert [record["source_id"] for record in manifest["files"]] == ["first"]
