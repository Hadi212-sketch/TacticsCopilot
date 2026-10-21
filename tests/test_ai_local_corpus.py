"""Synthetic offline acquisition/extraction/chunking tests; no article excerpts."""

from contextlib import ExitStack, redirect_stdout
from copy import deepcopy
from email.message import Message
import hashlib
import io
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from xml.sax.saxutils import escape

from tacticscopilot.ai.corpus_manifest import load_manifest
from tacticscopilot.ai.document_ingestion import (
    DownloadLimits, IngestionError, LocalCorpusStore, REVIEWED, _ReviewedRedirects,
    acquire, download, reviewed_source, validate_url,
)
from tacticscopilot.ai.document_extraction import (
    ExtractionError, config_hash, extract_document, inspect_article, normalize, sha256, validate_document,
)
from tacticscopilot.ai.document_chunking import ChunkConfig, ChunkingError, chunk_document, validate_chunks
from tacticscopilot.ai.local_corpus import main, process_source, run_corpus

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "corpus/literature_manifest.json"
SOURCE_ID = "casal2016-defensive-performance"
SYNTHETIC_SENTENCE = "Synthetic local observations have 12.50 units, α spacing and café terminology; no football finding is asserted. "


def xml_fixture(source, body=None, licence="https://creativecommons.org/licenses/by/4.0/"):
    """Bibliographic metadata plus invented prose, not licensed article text."""
    names = "".join('<contrib><name><given-names>' + escape(a.rsplit(' ', 1)[0]) + '</given-names><surname>'
                    + escape(a.rsplit(' ', 1)[1]) + '</surname></name></contrib>' for a in source['authors'])
    if body is None:
        body = '<sec id="s1"><title>Known heading</title>' + ''.join(
            f'<p id="p{i}">Synthetic paragraph {i}. {SYNTHETIC_SENTENCE * 4}</p>' for i in range(1, 5)) + '</sec>'
    return (f'<article article-type="research-article"><front><article-meta>'
            f'<article-id pub-id-type="doi">{source["doi"]}</article-id>'
            f'<title-group><article-title>{escape(source["title"])}</article-title></title-group>'
            f'<contrib-group content-type="author">{names}</contrib-group>'
            '<contrib-group content-type="editor"><contrib><name><given-names>Not</given-names>'
            '<surname>AnAuthor</surname></name></contrib></contrib-group>'
            f'<pub-date><year>{source["publication_year"]}</year></pub-date><permissions>'
            '<copyright-statement>Synthetic fixture notice.</copyright-statement>'
            f'<license><ext-link xmlns:xlink="http://www.w3.org/1999/xlink" xlink:href="{licence}">Synthetic licence.</ext-link>'
            '</license></permissions></article-meta></front><body>' + body + '</body>'
            '<back><ref-list><ref id="r1">SYNTHETIC_REFERENCE_NOT_BODY</ref></ref-list></back></article>').encode('utf-8')


class FakeResponse:
    def __init__(self, data, policy, media="application/xml", status=200, length=None, url=None, encoding=None):
        self.data = io.BytesIO(data)
        self.headers = Message()
        self.headers['Content-Type'] = media
        if length is not None:
            self.headers['Content-Length'] = str(length)
        if encoding is not None:
            self.headers['Content-Encoding'] = encoding
        self.status = status
        self.url = url or policy['url']

    def geturl(self): return self.url
    def read(self, size): return self.data.read(size)
    def __enter__(self): return self
    def __exit__(self, *args): return False


class LocalCorpusTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for target in ('socket.socket', 'socket.create_connection', 'socket.getaddrinfo',
                       'urllib.request.urlopen', 'http.client.HTTPConnection.connect',
                       'http.client.HTTPSConnection.connect'):
            self.stack.enter_context(patch(target, side_effect=AssertionError('network disabled')))
        self.manifest = load_manifest(MANIFEST)
        self.source, self.policy = reviewed_source(self.manifest, SOURCE_ID)
        self.raw = xml_fixture(self.source)
        self.receipt = {'source_id': SOURCE_ID, 'original_sha256': sha256(self.raw),
            'source_snapshot_sha256': config_hash(self.source), 'format': 'JATS_XML',
            'local_processing_review': 'APPROVED_CC_BY_PROSE_ONLY', 'external_ai_transmission': 'NOT_AUTHORIZED'}

    def document(self, raw=None):
        raw = self.raw if raw is None else raw
        receipt = {**self.receipt, 'original_sha256': sha256(raw)}
        return extract_document(raw, self.source, receipt)

    def repository(self):
        temp = self.stack.enter_context(tempfile.TemporaryDirectory())
        root = Path(temp)
        subprocess.run(['git', 'init', '-q'], cwd=root, check=True, capture_output=True)
        (root / '.gitignore').write_text('/.local_corpus/\n', encoding='utf-8')
        (root / 'manifest.json').write_bytes(MANIFEST.read_bytes())
        return root

    def fake_download(self, root, response=None):
        response = response or FakeResponse(self.raw, self.policy, length=len(self.raw))
        with patch('tacticscopilot.ai.document_ingestion.build_opener') as factory:
            factory.return_value.open.return_value = response
            result = acquire(SOURCE_ID, root / 'manifest.json', root, allow_network=True)
            request = factory.return_value.open.call_args.args[0]
            self.assertEqual(request.get_method(), 'GET')
            self.assertIsNone(request.data)
            self.assertEqual(request.full_url, self.policy['url'])
            return result

    def test_allowlist_and_rights_gate(self):
        self.assertEqual(set(REVIEWED), {'bauer2021-counterpressing', SOURCE_ID,
            'fassmeyer2021-situation-labeling', 'martens2021-space-control', 'welch2021-collective-states'})
        for source_id in [s['source_id'] for s in self.manifest['sources'] if s['source_id'] not in REVIEWED] + ['unknown', '../escape']:
            with self.subTest(source_id=source_id), self.assertRaisesRegex(IngestionError, 'NOT_ALLOWLISTED'):
                reviewed_source(self.manifest, source_id)

    def test_unknown_restricted_and_changed_permission_rejected(self):
        for status in ('UNKNOWN', 'RESTRICTED', 'CC_BY_NC_ND_4_0'):
            with self.subTest(status=status):
                m = deepcopy(self.manifest)
                next(s for s in m['sources'] if s['source_id'] == SOURCE_ID)['rights']['status'] = status
                with self.assertRaisesRegex(IngestionError, 'NOT_ELIGIBLE'):
                    reviewed_source(m, SOURCE_ID)
        self.source['rights']['external_ai_transmission'] = 'ALLOWED'
        with self.assertRaisesRegex(IngestionError, 'NOT_ELIGIBLE'):
            reviewed_source(self.manifest, SOURCE_ID)

    def test_changed_manifest_source_route_rejected(self):
        self.source['full_text_url'] = 'https://www.ebi.ac.uk/another.xml'
        with self.assertRaisesRegex(IngestionError, 'ROUTE_OR_EDITION'):
            reviewed_source(self.manifest, SOURCE_ID)

    def test_url_and_redirect_guards(self):
        for url in ('http://www.ebi.ac.uk/x', 'https://www.ebi.ac.uk/other', 'https://evil.invalid/x',
                    self.policy['url']+'?next=evil', self.policy['url']+'#section',
                    'https://user:secret@www.ebi.ac.uk/x'):
            with self.subTest(url=url), self.assertRaises(IngestionError):
                validate_url(url, self.policy)
        validate_url(self.policy['url'], self.policy)
        handler = _ReviewedRedirects(self.policy)
        with self.assertRaisesRegex(IngestionError, 'UNREVIEWED_URL'):
            handler.redirect_request(None, None, 302, '', {}, 'https://evil.invalid/x')
        with self.assertRaisesRegex(IngestionError, 'UNEXPECTED_REDIRECT'):
            handler.redirect_request(None, None, 302, '', {}, self.policy['url'])

    def test_download_limits_validated(self):
        for kwargs in ({'max_bytes': True}, {'max_bytes': 1}, {'timeout_seconds': 0},
                       {'timeout_seconds': 31}, {'total_seconds': float('nan')}, {'total_seconds': 61}):
            with self.subTest(kwargs=kwargs), self.assertRaises(IngestionError):
                DownloadLimits(**kwargs)

    def test_arbitrary_policy_even_on_known_host_rejected(self):
        policy={**self.policy,'url':'https://www.ebi.ac.uk/arbitrary'}
        with self.assertRaisesRegex(IngestionError,'UNREVIEWED_SOURCE_POLICY'):
            download(policy,DownloadLimits())

    def test_status_media_encoding_and_length_guards(self):
        cases = [({'status': 206}, 'HTTP_STATUS'), ({'media': 'application/pdf'}, 'MEDIA'),
                 ({'media': 'text/html'}, 'MEDIA'), ({'encoding': 'gzip'}, 'MEDIA'),
                 ({'media': 'application/xml; charset=iso-8859-1'}, 'CHARACTER_ENCODING'),
                 ({'length': len(self.raw)+1}, 'PARTIAL'), ({'length': 'bad'}, 'DECLARED_SIZE'),
                 ({'length': 20000000}, 'DECLARED_SIZE'), ({'url': 'https://evil.invalid'}, 'UNREVIEWED_URL')]
        for kwargs, reason in cases:
            with self.subTest(kwargs=kwargs), patch('tacticscopilot.ai.document_ingestion.build_opener') as factory:
                factory.return_value.open.return_value = FakeResponse(self.raw, self.policy, **kwargs)
                with self.assertRaisesRegex(IngestionError, reason):
                    download(self.policy, DownloadLimits())

    def test_actual_size_and_empty_response_rejected(self):
        for data, reason in ((b'', 'EMPTY'), (b'x'*2049, 'SIZE_LIMIT')):
            with self.subTest(reason=reason), patch('tacticscopilot.ai.document_ingestion.build_opener') as factory:
                factory.return_value.open.return_value = FakeResponse(data, self.policy)
                with self.assertRaisesRegex(IngestionError, reason):
                    download(self.policy, DownloadLimits(max_bytes=2048))

    def test_total_timeout_guard(self):
        with patch('tacticscopilot.ai.document_ingestion.build_opener') as factory, patch('tacticscopilot.ai.document_ingestion.time.monotonic', side_effect=[0, 61]):
            factory.return_value.open.return_value = FakeResponse(self.raw, self.policy)
            with self.assertRaisesRegex(IngestionError, 'TOTAL_DOWNLOAD_TIMEOUT'):
                download(self.policy, DownloadLimits())

    def test_transfer_errors_do_not_echo_server_content(self):
        with patch('tacticscopilot.ai.document_ingestion.build_opener') as factory:
            factory.return_value.open.side_effect = HTTPError(self.policy['url'], 403, 'SENSITIVE_SERVER_BODY', {}, None)
            with self.assertRaisesRegex(IngestionError, '^HTTP_403$'):
                download(self.policy, DownloadLimits())
            response = FakeResponse(self.raw, self.policy)
            response.read = lambda size: (_ for _ in ()).throw(OSError('SENSITIVE_SERVER_BODY'))
            factory.return_value.open.side_effect = None
            factory.return_value.open.return_value = response
            with self.assertRaisesRegex(IngestionError, '^NETWORK_OR_PARTIAL_TRANSFER_FAILURE$'):
                download(self.policy, DownloadLimits())

    def test_first_download_and_verified_cache(self):
        root = self.repository()
        raw, receipt, hit = self.fake_download(root)
        self.assertFalse(hit)
        self.assertEqual(raw, self.raw)
        self.assertEqual(receipt['original_sha256'], hashlib.sha256(self.raw).hexdigest())
        self.assertIn('+00:00', receipt['retrieved_at_utc'])
        with patch('tacticscopilot.ai.document_ingestion.download', side_effect=AssertionError('cache must avoid download')):
            cached = acquire(SOURCE_ID, root / 'manifest.json', root)
        self.assertEqual(cached, (raw, receipt, True))
        self.assertEqual(subprocess.check_output(['git','ls-files','--others','--exclude-standard'],cwd=root).decode().splitlines(), ['.gitignore','manifest.json'])

    def test_cache_miss_requires_explicit_network_authorization(self):
        root = self.repository()
        with self.assertRaisesRegex(IngestionError, 'NETWORK_NOT_AUTHORIZED'):
            acquire(SOURCE_ID, root/'manifest.json', root)
        self.assertFalse((root/'.local_corpus').exists())

    def test_corrupt_original_not_replaced_or_redownloaded(self):
        root = self.repository()
        _, receipt, _ = self.fake_download(root)
        path=root/'.local_corpus/sources'/SOURCE_ID/'originals'/(receipt['original_sha256']+'.xml')
        path.write_bytes(b'corrupt')
        with patch('tacticscopilot.ai.document_ingestion.download', side_effect=AssertionError('no repair')):
            with self.assertRaisesRegex(IngestionError, 'CACHE_INTEGRITY'):
                acquire(SOURCE_ID,root/'manifest.json',root,allow_network=True)
        self.assertEqual(path.read_bytes(), b'corrupt')

    def test_manifest_version_drift_fails_closed(self):
        root = self.repository()
        self.fake_download(root)
        path=root/'manifest.json'
        path.write_bytes(path.read_bytes()+b'\n')
        with self.assertRaisesRegex(IngestionError, 'CACHE_INTEGRITY'):
            acquire(SOURCE_ID,path,root)

    def test_incomplete_cache_fails_closed(self):
        root = self.repository()
        store=LocalCorpusStore(root)
        store.write_json(f'sources/{SOURCE_ID}/receipt.json', {'source_id':SOURCE_ID})
        with self.assertRaisesRegex(IngestionError, 'CACHE_CORRUPT'):
            acquire(SOURCE_ID,root/'manifest.json',root,allow_network=True)

    def test_missing_receipt_does_not_replace_a_previous_source_version(self):
        root=self.repository()
        self.fake_download(root)
        (root/'.local_corpus/sources'/SOURCE_ID/'receipt.json').unlink()
        with patch('tacticscopilot.ai.document_ingestion.download',side_effect=AssertionError('no replacement')):
            with self.assertRaisesRegex(IngestionError,'ORPHAN_ORIGINAL'):
                acquire(SOURCE_ID,root/'manifest.json',root,allow_network=True)

    def test_invalid_cached_timestamp_rejected(self):
        root=self.repository()
        self.fake_download(root)
        path=root/'.local_corpus/sources'/SOURCE_ID/'receipt.json'
        record=json.loads(path.read_text(encoding='utf-8'))
        record['retrieved_at_utc']='not a date'
        path.write_text(json.dumps(record),encoding='utf-8')
        with self.assertRaisesRegex(IngestionError,'CACHE_INVALID_RETRIEVAL_DATE'):
            acquire(SOURCE_ID,root/'manifest.json',root)

    def test_failed_download_does_not_persist_content(self):
        root = self.repository()
        with patch('tacticscopilot.ai.document_ingestion.download', side_effect=IngestionError('FAILED_TRANSFER')):
            with self.assertRaises(IngestionError):
                acquire(SOURCE_ID,root/'manifest.json',root,allow_network=True)
        self.assertFalse((root/'.local_corpus').exists())

    def test_storage_requires_git_exclusion(self):
        root = self.repository()
        (root/'.gitignore').write_text('',encoding='utf-8')
        with self.assertRaisesRegex(IngestionError, 'NOT_IGNORED'):
            LocalCorpusStore(root)

    def test_storage_path_and_immutable_write_guards(self):
        store=LocalCorpusStore(self.repository())
        for relative in ('../escape','C:/escape','C:escape'):
            with self.subTest(relative=relative), self.assertRaises(IngestionError): store.path(relative)
        p=store.write_immutable('synthetic/file.txt',b'first')
        store.write_immutable('synthetic/file.txt',b'first')
        with self.assertRaisesRegex(IngestionError, 'WOULD_CHANGE'):
            store.write_immutable('synthetic/file.txt',b'second')
        self.assertEqual(p.read_bytes(),b'first')

    def test_valid_identity_does_not_include_editors(self):
        identity=inspect_article(self.raw,self.source)
        self.assertTrue(identity['author_order_verified'])
        self.assertTrue(identity['title_verified'])

    def test_wrong_doi_title_year_authors_and_version_rejected(self):
        variants=[(self.raw.replace(self.source['doi'].encode(),b'10.1234/other'),'DOI_OR_TITLE'),
                  (self.raw.replace(b'<article-title>',b'<article-title>Changed '),'DOI_OR_TITLE'),
                  (self.raw.replace(b'<year>2016',b'<year>2017'),'YEAR_MISMATCH'),
                  (self.raw.replace(b'Claudio Alberto',b'Other Author'),'AUTHOR_ORDER'),
                  (self.raw.replace(b'<permissions>',b'<article-version>2</article-version><permissions>'),'UNREVIEWED_ARTICLE_VERSION')]
        for raw,reason in variants:
            with self.subTest(reason=reason), self.assertRaisesRegex(ExtractionError,reason): inspect_article(raw,self.source)

    def test_article_licence_not_inherited_from_manifest_alone(self):
        for licence in ('https://creativecommons.org/licenses/by-nc-nd/4.0/','https://example.org/rights'):
            with self.subTest(licence=licence), self.assertRaisesRegex(ExtractionError,'LICENCE_NOT_EXCLUSIVELY'):
                inspect_article(xml_fixture(self.source,licence=licence),self.source)

    def test_malformed_xml_entities_and_invalid_encoding(self):
        for raw in (b'<article>',b'\xff', b'<html>challenge</html>', self.raw.replace(b'<article ',b'<!DOCTYPE article [<!ENTITY x "bad">]><article '), self.raw.replace(b'<article ',b'<article specific-use="author-manuscript" ')):
            with self.subTest(raw_hash=sha256(raw)), self.assertRaises(ExtractionError): inspect_article(raw,self.source)

    def test_pdf_and_html_rejected_explicitly(self):
        for format_name,data in (('PDF',b'%PDF-broken'),('PUBLISHER_HTML',b'<html>not an article</html>')):
            with self.subTest(format_name=format_name), self.assertRaisesRegex(ExtractionError,'UNSUPPORTED_FORMAT'):
                inspect_article(data,self.source,format_name=format_name)

    def test_empty_or_irrelevant_body_rejected(self):
        for body in ('','<sec><title>References</title><p>not body</p></sec>','<fig><caption>Only a caption</caption></fig>'):
            with self.subTest(body=body), self.assertRaisesRegex(ExtractionError,'INSUFFICIENT_RELIABLE'):
                self.document(xml_fixture(self.source,body=body))

    def test_normalization_independent_expected_value(self):
        self.assertEqual(normalize(' Cafe\u0301\n  α  12.50\tunits '),'Café α 12.50 units')
        self.assertEqual(normalize('5-3-2 20,000 0.10% m²'),'5-3-2 20,000 0.10% m²')
        self.assertEqual(normalize(normalize(' a\n b ')),'a b')

    def test_known_heading_and_paragraph_offsets(self):
        doc=self.document()
        self.assertEqual(doc['text'][:13],'Known heading')
        self.assertEqual(doc['blocks'][0]['start'],0)
        self.assertEqual(doc['blocks'][0]['end'],13)
        self.assertEqual(doc['blocks'][1]['start'],15)
        self.assertEqual(doc['blocks'][1]['locator']['element_path'],'article/body/sec[1]/p[1]')
        self.assertEqual(doc['blocks'][1]['section_path'],['Known heading'])
        self.assertEqual(doc['counts']['paragraphs'],4)
        self.assertEqual(validate_document(doc),())

    def test_nested_sections_preserve_actual_hierarchy(self):
        tail=''.join(f'<p>Nested {i}. {SYNTHETIC_SENTENCE*3}</p>' for i in range(3))
        raw=xml_fixture(self.source, '<sec id="outer"><title>Outer</title><sec id="inner"><title>Inner</title>'+tail+'</sec></sec>')
        doc=self.document(raw)
        self.assertEqual(doc['blocks'][2]['section_path'],['Outer','Inner'])
        self.assertEqual(doc['blocks'][2]['locator']['element_id'],None)
        self.assertIsNone(doc['blocks'][2]['locator']['physical_page_index'])

    def test_reference_figures_formulae_and_math_paragraphs_quarantined(self):
        body='<sec><title>Body</title>'+''.join(f'<p>Retained {i}. {SYNTHETIC_SENTENCE*3}</p>' for i in range(3))
        body+='<fig><caption>CAPTION_MARKER</caption></fig><table-wrap><p>TABLE_MARKER</p></table-wrap>'
        body+='<p>FORMULA_MARKER <inline-formula>2+2</inline-formula></p><p>SUB_MARKER x<sub>1</sub></p>'
        body+='<p>GRAPHIC_MARKER <inline-graphic href="https://evil.invalid"/></p>'
        body+='<p>SCRIPT_MARKER <script>not prose</script></p></sec>'
        doc=self.document(xml_fixture(self.source,body))
        for marker in ('CAPTION_MARKER','TABLE_MARKER','FORMULA_MARKER','SUB_MARKER','GRAPHIC_MARKER','SCRIPT_MARKER','SYNTHETIC_REFERENCE_NOT_BODY'):
            self.assertNotIn(marker,doc['text'])
        self.assertEqual(doc['counts']['quarantined_research_paragraphs'],4)
        self.assertGreaterEqual(len(doc['excluded']),6)

    def test_citations_remain_context_not_attributed_original_findings(self):
        raw=self.raw.replace(b'Synthetic paragraph 1.',b'Synthetic paragraph 1 <xref ref-type="bibr" rid="r1">[9]</xref>.')
        doc=self.document(raw)
        b=doc['blocks'][1]
        self.assertEqual(b['claim_scope'],'CITATION_BEARING_AUTHOR_TEXT')
        self.assertIn('[9]',doc['text'][b['start']:b['end']])
        self.assertIn('CITED_WORK_CONTEXT_NOT_ORIGINAL_FINDING_VERIFIED',b['warnings'])

    def test_unrepresentable_section_heading_does_not_give_false_locators(self):
        body='<sec><title>Unsafe <sub>1</sub></title><p>QUARANTINE_SECTION_MARKER</p></sec>'
        body+='<sec><title>Reliable heading</title>'+''.join('<p>'+SYNTHETIC_SENTENCE*3+'</p>' for _ in range(3))+'</sec>'
        doc=self.document(xml_fixture(self.source,body))
        self.assertNotIn('QUARANTINE_SECTION_MARKER',doc['text'])
        self.assertEqual(doc['counts']['sections'],1)
        self.assertEqual(doc['excluded'][0]['reason'],'UNREPRESENTABLE_SECTION_HEADING')

    def test_wrong_original_hash_source_and_review_rejected(self):
        for patch_data in ({'original_sha256':'0'*64},{'source_id':'wrong'}, {'local_processing_review':'UNKNOWN'}, {'source_snapshot_sha256':'0'*64}):
            with self.subTest(patch_data=patch_data), self.assertRaises(ExtractionError):
                extract_document(self.raw,self.source,{**self.receipt,**patch_data})

    def test_source_immutability_and_repeatability(self):
        source_before=deepcopy(self.source)
        receipt_before=deepcopy(self.receipt)
        raw_before=bytes(self.raw)
        first=self.document()
        self.assertEqual(first,self.document())
        chunks=chunk_document(first)
        self.assertEqual(chunks,chunk_document(self.document()))
        self.assertEqual(self.source,source_before)
        self.assertEqual(self.receipt,receipt_before)
        self.assertEqual(self.raw,raw_before)

    def test_unbroken_unicode_token_can_be_split_after_heading(self):
        body='<sec><title>Heading</title>'+''.join('<p>'+('α'*601)+f' {i}</p>' for i in range(3))+'</sec>'
        doc=self.document(xml_fixture(self.source,body))
        chunks=chunk_document(doc,ChunkConfig(200,40))
        self.assertTrue(chunks[0]['text'].startswith('Heading\n\nα'))
        self.assertEqual(validate_chunks(doc,chunks),())
        self.assertTrue(all(len(c['text'])<=200 for c in chunks))

    def test_chunk_exact_unicode_spans_hash_and_id(self):
        doc=self.document()
        chunks=chunk_document(doc,ChunkConfig(max_chars=700,overlap_chars=100))
        for c in chunks:
            self.assertEqual(c['text'],doc['text'][c['start']:c['end']])
            self.assertEqual(c['text_sha256'],hashlib.sha256(c['text'].encode('utf-8')).hexdigest())
            settings=json.dumps(c['chunker_config'],sort_keys=True,ensure_ascii=False,separators=(',',':')).encode('utf-8')
            expected=f"{SOURCE_ID}:{doc['normalized_document_sha256']}:{c['start']}-{c['end']}:{hashlib.sha256(settings).hexdigest()}"
            self.assertEqual(c['chunk_id'],expected)
            self.assertEqual(c['source']['rights'],self.source['rights'])
        self.assertNotEqual(len(doc['text']),len(doc['text'].encode('utf-8')))
        self.assertEqual(validate_chunks(doc,chunks),())

    def test_chunk_configuration_and_stable_identity(self):
        for kwargs in ({'max_chars':99},{'overlap_chars':900},{'max_chars':True},{'version':'other'}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ChunkingError): ChunkConfig(**kwargs)
        doc=self.document()
        a=chunk_document(doc,ChunkConfig(700,100))
        b=chunk_document(doc,ChunkConfig(700,50))
        self.assertNotEqual(a[0]['chunk_id'],b[0]['chunk_id'])

    def test_chunk_preserves_heading_with_first_passage(self):
        chunks=chunk_document(self.document(),ChunkConfig(700,0))
        self.assertTrue(chunks[0]['text'].startswith('Known heading\n\nSynthetic paragraph 1.'))
        self.assertTrue(all('Synthetic' in c['text'] for c in chunks))

    def test_long_paragraph_hard_limits_and_overlap(self):
        chunks=chunk_document(self.document(),ChunkConfig(200,40))
        self.assertTrue(any(c['start']<previous['end'] for previous,c in zip(chunks,chunks[1:])))
        for previous,c in zip(chunks,chunks[1:]):
            self.assertLessEqual(previous['end']-c['start'],40)
            self.assertGreater(c['start'],previous['start'])
        self.assertTrue(all(len(c['text'])<=200 for c in chunks))

    def test_no_overlapping_paragraphs_when_budget_zero(self):
        chunks=chunk_document(self.document(),ChunkConfig(700,0))
        self.assertTrue(all(c['start']>=p['end'] for p,c in zip(chunks,chunks[1:])))

    def test_sections_and_documents_never_merged(self):
        body=''.join('<sec><title>Section '+str(i)+'</title>'+''.join('<p>'+SYNTHETIC_SENTENCE*2+'</p>' for _ in range(3))+'</sec>' for i in range(2))
        doc=self.document(xml_fixture(self.source,body))
        chunks=chunk_document(doc)
        self.assertEqual(len(chunks),2)
        self.assertNotEqual(chunks[0]['section_key'],chunks[1]['section_key'])
        other_source=next(s for s in self.manifest['sources'] if s['source_id']=='fassmeyer2021-situation-labeling')
        other_raw=xml_fixture(other_source,body)
        other_doc=extract_document(other_raw,other_source,{**self.receipt,'source_id':other_source['source_id'],
            'source_snapshot_sha256':config_hash(other_source),'original_sha256':sha256(other_raw)})
        self.assertNotEqual(chunks[0]['chunk_id'],chunk_document(other_doc)[0]['chunk_id'])

    def test_chunk_tampering_locators_hash_rights_and_warnings_detected(self):
        doc=self.document()
        changes=[('text','changed'),('chunk_id','wrong'),('start',-1),('section_path',['Invented']),
                 ('locators',[]),('warnings',[]),('external_ai_transmission','ALLOWED')]
        for key,value in changes:
            with self.subTest(key=key):
                chunks=chunk_document(doc)
                chunks[0][key]=value
                self.assertTrue(validate_chunks(doc,chunks))
        chunks=chunk_document(doc)
        chunks[0]['source']['rights']['status']='UNKNOWN'
        self.assertIn('inherited_provenance',validate_chunks(doc,chunks))

    def test_duplicate_chunk_and_missing_body_coverage_rejected(self):
        doc=self.document()
        chunks=chunk_document(doc,ChunkConfig(700,0))
        self.assertIn('chunk_identity',validate_chunks(doc,chunks+[deepcopy(chunks[0])]))
        self.assertIn('body_coverage_gap',validate_chunks(doc,chunks[:-1]))

    def test_document_span_and_locator_tampering_detected(self):
        doc=self.document()
        doc['blocks'][1]['locator']['printed_page_label']='7'
        self.assertIn('locator',validate_document(doc))
        with self.assertRaises(ChunkingError): chunk_document(doc)

    def test_document_rights_or_uncertainty_cannot_be_upgraded_before_chunking(self):
        for field in ('rights','warnings','status','configuration'):
            with self.subTest(field=field):
                doc=self.document()
                if field=='rights': doc['source']['rights']['external_ai_transmission']='ALLOWED'
                if field=='warnings': doc['warnings']=[]
                if field=='status': doc['status']='VERIFIED'
                if field=='configuration': doc['extractor_config_sha256']='0'*64
                self.assertTrue(validate_document(doc))
                with self.assertRaises(ChunkingError): chunk_document(doc)

    def test_pipeline_stores_content_only_under_ignored_root_and_summary_has_no_prose(self):
        root=self.repository()
        self.fake_download(root)
        first=process_source(SOURCE_ID,root/'manifest.json',root)
        second=process_source(SOURCE_ID,root/'manifest.json',root)
        self.assertEqual(first,second)
        safe=json.dumps(first)
        self.assertNotIn('Synthetic paragraph',safe)
        self.assertNotIn('Synthetic fixture notice',safe)
        self.assertNotIn('text"',safe)
        self.assertEqual(first['same_input_determinism'],'PASS')
        paths=[p for p in (root/'.local_corpus').rglob('*') if p.is_file()]
        self.assertTrue(any(p.name=='chunks.json' for p in paths))
        self.assertEqual(subprocess.check_output(['git','ls-files'],cwd=root),b'')

    def test_all_noneligible_sources_remain_unprocessed(self):
        root=self.repository()
        disallowed=[s['source_id'] for s in self.manifest['sources'] if s['source_id'] not in REVIEWED]
        report=run_corpus(root/'manifest.json',root,allow_network=True,source_ids=disallowed)
        self.assertEqual(report['processed'],0)
        self.assertTrue(all(r['reason']=='SOURCE_NOT_ALLOWLISTED_METADATA_ONLY' for r in report['results']))
        self.assertFalse((root/'.local_corpus').exists())

    def test_cli_cache_only_and_network_blocking(self):
        root=self.repository()
        with patch('sys.argv',['local_corpus','--repository',str(root),'--manifest',str(root/'manifest.json'),'--source',SOURCE_ID]), redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(),2)
        self.assertIn('CACHE_MISS_NETWORK_NOT_AUTHORIZED',out.getvalue())
        with self.assertRaisesRegex(AssertionError,'network disabled'): socket.socket()
        with self.assertRaisesRegex(AssertionError,'network disabled'): socket.getaddrinfo('www.ebi.ac.uk',443)

    def test_fresh_application_imports_make_no_network_calls(self):
        script='''
import socket, urllib.request, http.client, sys
sys.path.insert(0, 'src')
def blocked(*args, **kwargs): raise AssertionError('unexpected import-time network')
socket.socket = socket.create_connection = socket.getaddrinfo = blocked
urllib.request.urlopen = blocked
http.client.HTTPConnection.connect = http.client.HTTPSConnection.connect = blocked
from tacticscopilot.ai import document_ingestion, document_extraction, document_chunking, local_corpus
print('PASS: imports are offline')
'''
        result=subprocess.run([sys.executable,'-c',script],cwd=ROOT,capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
        self.assertEqual(result.stdout.strip(),'PASS: imports are offline')


if __name__ == '__main__':
    unittest.main()
