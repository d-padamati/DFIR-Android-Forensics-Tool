"""Service-boundary regression tests using synthetic case and evidence data."""

import tempfile
import unittest
from pathlib import Path

from cybrot.application.services import CaseService, CreateCaseRequest, EvidenceService


class ApplicationServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1])
        self.root = Path(self.temp.name)
        self.case_dir = self.root / "case"
        self.case_service = CaseService()
        self.evidence_service = EvidenceService()

    def tearDown(self):
        self.temp.cleanup()

    def test_case_service_creates_and_reopens_using_existing_case_format(self):
        request = CreateCaseRequest(
            case_dir=self.case_dir, case_id="SERVICE-001", name="Service fixture",
            examiner="Synthetic examiner", organization="Test lab", notes="No real evidence",
        )

        created = self.case_service.create_case(request)
        reopened = self.case_service.open_case(self.case_dir)

        self.assertEqual(created["case_id"], "SERVICE-001")
        self.assertEqual(reopened["organization"], "Test lab")
        self.assertEqual(reopened["schema_version"], created["schema_version"])

    def test_evidence_service_imports_and_lists_files_without_changing_sources(self):
        self.case_service.create_case(CreateCaseRequest(
            case_dir=self.case_dir, case_id="SERVICE-002", name="Evidence fixture", examiner="Tester"))
        source = self.root / "source.txt"
        source.write_text("synthetic source", encoding="utf-8")

        imported = self.evidence_service.import_files(self.case_dir, [source], "Tester")
        listed = self.evidence_service.list_evidence(self.case_dir)

        self.assertEqual(imported[0]["copy_mode"], "reference")
        self.assertEqual(listed[0]["evidence_id"], imported[0]["evidence_id"])
        self.assertEqual(source.read_text(encoding="utf-8"), "synthetic source")

    def test_directory_import_excludes_case_contents_and_imports_nested_files(self):
        source_dir = self.root / "acquisition"
        case_dir = source_dir / "case"
        self.case_service.create_case(CreateCaseRequest(
            case_dir=case_dir, case_id="SERVICE-003", name="Folder fixture", examiner="Tester"))
        (case_dir / "evidence" / "existing.bin").write_bytes(b"already in the case")
        nested = source_dir / "nested" / "artifact.bin"
        nested.parent.mkdir(parents=True)
        nested.write_bytes(b"synthetic artifact")

        imported = self.evidence_service.import_directory(case_dir, source_dir, "Tester")

        self.assertEqual(len(imported), 1)
        self.assertEqual(imported[0]["file_name"], "artifact.bin")
        self.assertEqual(Path(imported[0]["source_path"]), nested.resolve())

    def test_directory_import_rejects_empty_folder(self):
        self.case_service.create_case(CreateCaseRequest(
            case_dir=self.case_dir, case_id="SERVICE-004", name="Empty fixture", examiner="Tester"))
        source_dir = self.root / "empty"
        source_dir.mkdir()

        with self.assertRaisesRegex(ValueError, "No regular evidence files"):
            self.evidence_service.import_directory(self.case_dir, source_dir, "Tester")


if __name__ == "__main__":
    unittest.main()

