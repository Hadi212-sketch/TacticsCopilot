"""Explicit, bounded, local-only acquisition of the five reviewed candidates.

Nothing is downloaded at import. No arbitrary URL, mirror discovery, external
model, document processor or content-bearing stdout is supported.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import http.client
import json
from pathlib import Path
import subprocess
import time
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from .corpus_manifest import load_manifest
from .document_extraction import ExtractionError, config_hash, inspect_article, sha256

ACQUISITION_VERSION = "reviewed-acquisition-v1"
REVIEW_DATE = "2026-10-21"
CC_BY = "https://creativecommons.org/licenses/by/4.0/"
# Each exact route is reviewed explicitly; there is no automatic mirror fallback.
REVIEWED = {
    "bauer2021-counterpressing": {
        "doi": "10.1007/s10618-021-00763-7", "format": "PUBLISHER_HTML",
        "manifest_url": "https://link.springer.com/article/10.1007/s10618-021-00763-7",
        "url": "https://link.springer.com/article/10.1007/s10618-021-00763-7",
    },
    "casal2016-defensive-performance": {
        "doi": "10.3390/sports4040054", "format": "JATS_XML",
        "manifest_url": "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML",
        "url": "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC5968892/fullTextXML",
    },
    "fassmeyer2021-situation-labeling": {
        "doi": "10.3389/fspor.2021.725431", "format": "JATS_XML",
        "manifest_url": "https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.725431/pdf",
        "url": "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8595941/fullTextXML",
    },
    "martens2021-space-control": {
        "doi": "10.3389/fspor.2021.676179", "format": "JATS_XML",
        "manifest_url": "https://www.frontiersin.org/journals/sports-and-active-living/articles/10.3389/fspor.2021.676179/full",
        "url": "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8322620/fullTextXML",
    },
    "welch2021-collective-states": {
        "doi": "10.1371/journal.pone.0251970", "format": "JATS_XML",
        "manifest_url": "https://journals.plos.org/plosone/article?id=10.1371/journal.pone.0251970",
        "url": "https://www.ebi.ac.uk/europepmc/webservices/rest/PMC8143424/fullTextXML",
    },
}
ALLOWED_HOSTS = {"www.ebi.ac.uk", "link.springer.com"}
XML_MEDIA = {"application/xml", "text/xml"}


class IngestionError(ValueError):
    """Fixed reason code only; never propagate source text or server bodies."""


@dataclass(frozen=True)
class DownloadLimits:
    max_bytes: int = 10 * 1024 * 1024
    timeout_seconds: float = 25
    total_seconds: float = 60

    def __post_init__(self):
        if (type(self.max_bytes) is not int or not 1024 <= self.max_bytes <= 10 * 1024 * 1024
                or type(self.timeout_seconds) not in (int, float) or not 0 < self.timeout_seconds <= 30
                or type(self.total_seconds) not in (int, float) or not 0 < self.total_seconds <= 60):
            raise IngestionError("INVALID_DOWNLOAD_LIMITS")


def reviewed_source(manifest: dict, source_id: str) -> tuple[dict, dict]:
    if source_id not in REVIEWED:
        raise IngestionError("SOURCE_NOT_ALLOWLISTED_METADATA_ONLY")
    matches = [s for s in manifest["sources"] if s["source_id"] == source_id]
    if len(matches) != 1:
        raise IngestionError("SOURCE_NOT_IN_VALIDATED_MANIFEST")
    source, policy = matches[0], REVIEWED[source_id]
    rights = source["rights"]
    if (rights["status"] != "CC_BY_4_0" or rights["license_url"] != CC_BY
            or rights["local_text_processing"] != "CONDITIONAL"
            or rights["external_ai_transmission"] != "NOT_AUTHORIZED"
            or source["access"]["status"] != "FULL_TEXT_VERIFIED"):
        raise IngestionError("SOURCE_RIGHTS_OR_ACCESS_NOT_ELIGIBLE")
    if source["doi"] != policy["doi"] or source["full_text_url"] != policy["manifest_url"]:
        raise IngestionError("MANIFEST_ROUTE_OR_EDITION_REQUIRES_REVIEW")
    return source, policy


def validate_url(url: str, policy: dict) -> None:
    try:
        parts = urlsplit(url)
        if (url != policy["url"] or parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS
                or parts.username is not None or parts.password is not None
                or parts.port not in (None, 443) or parts.fragment or any(c.isspace() for c in url)):
            raise IngestionError("UNREVIEWED_URL_OR_REDIRECT")
    except (TypeError, ValueError) as exc:
        raise IngestionError("UNREVIEWED_URL_OR_REDIRECT") from exc


class _ReviewedRedirects(HTTPRedirectHandler):
    def __init__(self, policy):
        super().__init__()
        self.policy = policy

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        # No cross-route redirects were approved in this review, even on a known
        # hostname. Do not follow a login, challenge, alternate edition or mirror.
        validate_url(newurl, self.policy)
        raise IngestionError("UNEXPECTED_REDIRECT")


def download(policy: dict, limits: DownloadLimits) -> tuple[bytes, dict]:
    """The sole application network boundary: one approved HTTPS GET, no uploads."""
    if policy not in REVIEWED.values():
        raise IngestionError("UNREVIEWED_SOURCE_POLICY")
    validate_url(policy["url"], policy)
    opener = build_opener(ProxyHandler({}), _ReviewedRedirects(policy))
    request = Request(policy["url"], method="GET", headers={
        "User-Agent": "TacticsCopilot-academic-local-ingestion/0.1",
        "Accept": "application/xml,text/xml" if policy["format"] == "JATS_XML" else "text/html",
        "Accept-Encoding": "identity",
    })
    started = time.monotonic()
    try:
        with opener.open(request, timeout=limits.timeout_seconds) as response:
            validate_url(response.geturl(), policy)
            if response.status != 200:
                raise IngestionError("HTTP_STATUS_NOT_200")
            media = response.headers.get_content_type().lower()
            allowed = XML_MEDIA if policy["format"] == "JATS_XML" else {"text/html"}
            if media not in allowed or response.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise IngestionError("UNEXPECTED_MEDIA_OR_CONTENT_ENCODING")
            charset = response.headers.get_content_charset()
            if charset and charset.lower() not in {"utf-8", "utf8"}:
                raise IngestionError("UNREVIEWED_CHARACTER_ENCODING")
            declared = response.headers.get("Content-Length")
            if declared is not None and (not declared.isdecimal() or int(declared) > limits.max_bytes):
                raise IngestionError("DECLARED_SIZE_INVALID_OR_TOO_LARGE")
            chunks, size = [], 0
            while True:
                if time.monotonic() - started > limits.total_seconds:
                    raise IngestionError("TOTAL_DOWNLOAD_TIMEOUT")
                block = response.read(min(65536, limits.max_bytes - size + 1))
                if not block:
                    break
                size += len(block)
                if size > limits.max_bytes:
                    raise IngestionError("DOWNLOAD_SIZE_LIMIT")
                chunks.append(block)
            if not size or (declared is not None and size != int(declared)):
                raise IngestionError("EMPTY_OR_PARTIAL_DOWNLOAD")
            return b"".join(chunks), {"resolved_url": response.geturl(), "content_type": media,
                "retrieved_at_utc": datetime.now(timezone.utc).isoformat(), "byte_count": size}
    except HTTPError as exc:
        raise IngestionError(f"HTTP_{exc.code}") from None
    except (URLError, OSError, http.client.HTTPException) as exc:
        raise IngestionError("NETWORK_OR_PARTIAL_TRANSFER_FAILURE") from None


class LocalCorpusStore:
    """All content writes are confined to a verified ignored .local_corpus root."""

    def __init__(self, repository_root: str | Path):
        self.repository_root = Path(repository_root).resolve(strict=True)
        self.root = self.repository_root / ".local_corpus"
        result = subprocess.run(["git", "check-ignore", "-q", "--", ".local_corpus/protection-check"],
                                cwd=self.repository_root, capture_output=True)
        tracked = subprocess.run(["git", "ls-files", "--", ".local_corpus"],
                                 cwd=self.repository_root, capture_output=True)
        if result.returncode != 0 or tracked.returncode != 0 or tracked.stdout:
            raise IngestionError("LOCAL_STORAGE_NOT_IGNORED_OR_ALREADY_TRACKED")
        self.path("sources")  # Check links before creating anything.

    def path(self, relative: str) -> Path:
        path = self.root / relative
        if (Path(relative).is_absolute() or Path(relative).drive or ".." in Path(relative).parts
                or not path.is_relative_to(self.root)):
            raise IngestionError("UNSAFE_LOCAL_PATH")
        current = path
        while current != self.repository_root:
            if current.is_symlink() or (hasattr(current, "is_junction") and current.is_junction()):
                raise IngestionError("LOCAL_STORAGE_LINK_REJECTED")
            if current.parent == current:
                raise IngestionError("LOCAL_STORAGE_ESCAPE")
            current = current.parent
        if not path.resolve().is_relative_to(self.root.resolve()):
            raise IngestionError("LOCAL_STORAGE_ESCAPE")
        return path

    def write_immutable(self, relative: str, data: bytes) -> Path:
        path = self.path(relative)
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            with path.open("xb") as handle:
                handle.write(data)
        except FileExistsError:
            if path.read_bytes() != data:
                raise IngestionError("EXISTING_ARTIFACT_WOULD_CHANGE") from None
        return path

    def write_json(self, relative: str, value: dict | list) -> Path:
        return self.write_immutable(relative, (json.dumps(value, ensure_ascii=False, sort_keys=True,
                    indent=2, allow_nan=False) + "\n").encode("utf-8"))


def acquire(source_id: str, manifest_path: str | Path, repository_root: str | Path, *,
            allow_network: bool = False, limits: DownloadLimits | None = None) -> tuple[bytes, dict, bool]:
    """Return verified original bytes, immutable receipt, and cache-hit flag.

    The first successful acquisition fixes the reviewed bytes. Cache corruption,
    source/manifest/policy drift and interrupted writes fail closed; nothing is
    silently repaired or overwritten. A different edition needs a new review.
    """
    manifest = load_manifest(manifest_path)
    source, policy = reviewed_source(manifest, source_id)
    store = LocalCorpusStore(repository_root)
    manifest_hash = sha256(Path(manifest_path).read_bytes())
    policy_hash = config_hash({"version": ACQUISITION_VERSION, "review_date": REVIEW_DATE, **policy})
    receipt_path = store.path(f"sources/{source_id}/receipt.json")
    if receipt_path.exists():
        try:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
            raw_hash = receipt["original_sha256"]
            if not isinstance(raw_hash, str) or len(raw_hash) != 64 or any(c not in "0123456789abcdef" for c in raw_hash):
                raise IngestionError("CACHE_RECEIPT_INVALID")
            raw_path = store.path(f"sources/{source_id}/originals/{raw_hash}.xml")
            if raw_path.stat().st_size > 10 * 1024 * 1024:
                raise IngestionError("CACHE_SIZE_LIMIT")
            data = raw_path.read_bytes()
            try:
                retrieved_at = datetime.fromisoformat(receipt["retrieved_at_utc"])
            except (ValueError, TypeError):
                raise IngestionError("CACHE_INVALID_RETRIEVAL_DATE") from None
            if retrieved_at.tzinfo is None or receipt.get("external_ai_transmission") != "NOT_AUTHORIZED":
                raise IngestionError("CACHE_DATE_OR_PERMISSION_MISMATCH")
            if (sha256(data) != raw_hash or receipt["manifest_sha256"] != manifest_hash
                    or receipt["source_snapshot_sha256"] != config_hash(source)
                    or receipt["acquisition_policy_sha256"] != policy_hash
                    or receipt["source_id"] != source_id or receipt["byte_count"] != len(data)
                    or receipt["local_processing_review"] != "APPROVED_CC_BY_PROSE_ONLY"
                    or receipt["resolved_url"] != policy["url"] or receipt["format"] != policy["format"]
                    or receipt["content_type"] not in XML_MEDIA):
                raise IngestionError("CACHE_INTEGRITY_OR_REVIEW_MISMATCH")
            if inspect_article(data, source, format_name=policy["format"]) != receipt["identity"]:
                raise IngestionError("CACHE_IDENTITY_MISMATCH")
            return data, receipt, True
        except (KeyError, TypeError, OSError, UnicodeError, json.JSONDecodeError, ExtractionError):
            raise IngestionError("CACHE_CORRUPT_OR_INCOMPLETE") from None
    originals = store.path(f"sources/{source_id}/originals")
    if originals.exists() and any(originals.iterdir()):
        raise IngestionError("ORPHAN_ORIGINAL_REQUIRES_PROVENANCE_REVIEW")
    if not allow_network:
        raise IngestionError("CACHE_MISS_NETWORK_NOT_AUTHORIZED")
    data, transport = download(policy, limits or DownloadLimits())
    identity = inspect_article(data, source, format_name=policy["format"])
    raw_hash = sha256(data)
    receipt = {"schema_version": 1, "source_id": source_id, "requested_url": policy["url"], **transport,
               "original_sha256": raw_hash, "manifest_sha256": manifest_hash,
               "source_snapshot_sha256": config_hash(source), "acquisition_policy_sha256": policy_hash,
               "acquisition_version": ACQUISITION_VERSION, "review_date": REVIEW_DATE,
               "format": policy["format"], "identity": identity,
               "local_processing_review": "APPROVED_CC_BY_PROSE_ONLY",
               "external_ai_transmission": "NOT_AUTHORIZED"}
    store.write_immutable(f"sources/{source_id}/originals/{raw_hash}.xml", data)
    store.write_json(f"sources/{source_id}/receipt.json", receipt)
    return data, receipt, False
