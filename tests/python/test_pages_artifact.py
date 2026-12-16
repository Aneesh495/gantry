"""Keep the Pages deployment scoped to the artifact from this attempt."""

from pathlib import Path
import re
import unittest


class PagesArtifactTest(unittest.TestCase):
    def test_upload_and_deploy_share_an_attempt_scoped_artifact_name(self):
        workflow = Path(__file__).resolve().parents[2] / ".github/workflows/pages.yml"
        steps = re.split(r"^      - ", workflow.read_text(encoding="utf-8"), flags=re.M)
        names = []
        for action, key in (
            ("upload-pages-artifact", "name"),
            ("deploy-pages", "artifact_name"),
        ):
            matches = [step for step in steps if f"uses: actions/{action}@" in step]
            self.assertEqual(len(matches), 1, action)
            match = re.search(rf"^          {key}:\s*(.+)$", matches[0], re.M)
            self.assertIsNotNone(match, f"missing {action} input {key}")
            names.append(match.group(1).strip())
        self.assertEqual(names[0], names[1])
        self.assertIn("${{ github.run_attempt }}", names[0])
        first, second = (
            names[0].replace("${{ github.run_attempt }}", attempt)
            for attempt in ("1", "2")
        )
        self.assertNotEqual(first, second)
