"""ReportService tests for escaped content, hashes, and audit provenance."""

import hashlib
import tempfile
import unittest
from pathlib import Path

from cybrot.application.services import CaseService, CreateCaseRequest, EvidenceService, ReportService
from cybrot.case_store import list_audit_events, store_analysis_results


class ReportServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        self.case = CaseService().create_case(CreateCaseRequest(
            case_dir=self.case_dir, case_id="<CASE-1>", name="Synthetic <case>", examiner="Tester"))
        self.evidence_path = self.root / "evidence.txt"
        self.evidence_path.write_text("synthetic report fixture", encoding="utf-8")
        evidence = EvidenceService().import_files(self.case_dir, [self.evidence_path], "Tester")[0]
        store_analysis_results(self.case_dir, evidence["evidence_id"], parser_id="test.parser",
                               parser_version="1.0", actor="Tester", records=[{
                                   "artifact_type": "message", "title": "<script>synthetic</script>",
                                   "event_time": None, "source_locator": "sms.rowid=1",
                                   "details": {"body": "synthetic"},
                               }])
        self.report_service = ReportService()

    def tearDown(self):
        self.temp.cleanup()

    def test_export_html_escapes_metadata_hashes_report_and_records_audit(self):
        target = self.root / "exports" / "case.html"

        result = self.report_service.export_html(self.case_dir, self.case, target)

        content = target.read_text(encoding="utf-8")
        self.assertIn("Synthetic &lt;case&gt;", content)
        self.assertIn("&lt;script&gt;synthetic&lt;/script&gt;", content)
        self.assertEqual(result.sha256, hashlib.sha256(target.read_bytes()).hexdigest())
        events = list_audit_events(self.case_dir)
        self.assertTrue(any(event["action"] == "report_exported" for event in events))


if __name__ == "__main__":
    unittest.main()

