import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "factory.py"


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def call(self, *args, stdin="", code=0):
        p = subprocess.run([sys.executable, SCRIPT, *args], cwd=self.root, input=stdin,
                           text=True, capture_output=True)
        self.assertEqual(p.returncode, code, p.stdout+p.stderr)
        return p.stdout+p.stderr

    def test_mobile(self):
        output = self.call("init", stdin="Android and iOS app\nSend push notifications\n\n1\n")
        self.assertIn("Expo", output)
        self.assertIn("Expo", (self.root/".factory/project.json").read_text())
        self.assertIn("REQ-002: Send", (self.root/"reqt.txt").read_text())
        self.call("init", code=1)
        self.call("validate", code=1)

    def test_cli_alternatives(self):
        output = self.call("init", stdin="Build a CLI to organize photos\n\n2\n")
        self.assertIn("Go + Cobra", output)
        self.assertNotIn("Django", output)
        self.assertIn("Go + Cobra", (self.root/".factory/project.json").read_text())

    def test_cancel(self):
        self.call("init", stdin="build a blog\n\nq\n", code=1)
        self.assertFalse(list(self.root.iterdir()))

    def test_adopt(self):
        req = self.root/"reqt.txt"
        req.write_text("REQ-001: Import CSV\n")
        self.call("init", code=1)
        self.call("adopt", stdin="Rust with clap\n")
        self.assertIn("Rust with clap", (self.root/".factory/project.json").read_text())
        req.write_text("REQ-001: Import TSV\n")
        self.call("validate", code=1)
        self.call("sync","Change format")
        history = (self.root/"reqt-history.md").read_text()
        self.assertIn("Import CSV → Import TSV", history)
        req.write_text("REQ-001: [retired] Import TSV\n")
        self.call("sync","Remove")
        req.write_text("REQ-001: Other\n")
        self.call("sync","Reuse", code=1)

    def test_process_e2e_and_selection(self):
        def git(*args):
            subprocess.run(["git",*args], cwd=self.root, check=True, capture_output=True)
        git("init")
        (self.root/"brief").write_text("CLI prints hello\nCLI prints goodbye\n")
        self.call("init","--from-file","brief",stdin="1\n")
        suites = []
        for i, name in enumerate(["hello","goodbye"],1):
            (self.root/f"{name}.py").write_text(f"print('{name}')\n")
            check = ("import subprocess,sys; "
                     f"out=subprocess.check_output([sys.executable,'{name}.py']); "
                     f"sys.exit(out.strip()!=b'{name}')")
            suites.append(dict(kind="e2e",paths=[name+".py"],requirements=[f"REQ-{i:03d}"],
                               command=[sys.executable,"-c",check]))
        (self.root/".factory/tests.json").write_text(json.dumps(suites))
        git("add",".")
        git("-c","user.name=Test","-c","user.email=test@example.org","commit","-m","initial")
        self.assertEqual(self.call("test","all").count("Running"),2)
        (self.root/"hello.py").write_text("print('wrong')")
        git("add","hello.py")
        self.assertEqual(self.call("test","affected",code=1).count("Running"),1)
        (self.root/"unknown").touch()
        self.assertEqual(self.call("test","affected",code=1).count("Running"),2)
