"""Run Nicol's actual Plan shell in an isolated offline harness."""
import os
from pathlib import Path
import subprocess
import unittest

import yaml

WORKFLOW = None
SAVE_STATE = None
OVERLAY = None

class WorkflowHardening(unittest.TestCase):
    def setUp(self):
        self.workflow = yaml.safe_load(WORKFLOW)
        self.plan = next(s["run"] for s in self.workflow["jobs"]["plan"]["steps"] if s.get("id") == "p")

    def run_plan(self, event, enabled, task="produce", mode="full", ep="ep08", schedule="0 2 * * *"):
        stub = """
python3() {
  case "$*" in
    *config.json*) echo "$MOCK_ENABLED" ;;
    *"'task'"*) echo "$REQUESTED_TASK" ;;
    *"'episode'"*) echo "$REQUESTED_EPISODE" ;;
    *"'mode'"*) echo "$REQUESTED_MODE" ;;
    *) return 92 ;;
  esac
}
git() { echo /usr/bin/true; }
"""
        env = dict(os.environ, EVENT=event, MOCK_ENABLED=enabled, REQUESTED_TASK=task,
                   REQUESTED_MODE=mode, REQUESTED_EPISODE=ep, REQUESTED_CHAIN="false",
                   REQUESTED_REPLACEMENT="", REQUESTED_GEMINI_PRIORITY="auto",
                   SCHEDULE=schedule, GITHUB_OUTPUT="/dev/stdout", GITHUB_STEP_SUMMARY="/dev/stderr")
        return subprocess.run(["bash","-c",stub + self.plan], capture_output=True,text=True,env=env)

    def test_paused_schedule_and_push_never_render(self):
        for event in ("schedule","push","repository_dispatch"):
            r = self.run_plan(event,"false",mode="rerender")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("task=none\n",r.stdout)
            self.assertIn("mode=plan\n",r.stdout)
            self.assertIn("chain=false\n",r.stdout)

    def test_paused_manual_regular_render_fails_explicitly(self):
        for mode in ("rerender","full","plan"):
            r = self.run_plan("workflow_dispatch","false",mode=mode)
            self.assertEqual(r.returncode,2)
            self.assertIn("production is paused",r.stderr)

    def test_valid_production_and_rerender(self):
        for mode in ("rerender","full"):
            r = self.run_plan("workflow_dispatch","true",mode=mode,ep="ep08")
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn("task=produce\n",r.stdout)
            self.assertIn(f"mode={mode}\n",r.stdout)
            self.assertIn("episode=ep08\n",r.stdout)

    def test_rerender_requires_production_and_exact_full_id(self):
        for task,ep in (("publish","ep08"),("produce",""),("produce","short_ep08")):
            r = self.run_plan("workflow_dispatch","true",task=task,mode="rerender",ep=ep)
            self.assertEqual(r.returncode,2)
            self.assertIn("Rerender requires",r.stderr)

    def test_invalid_mode_never_becomes_full(self):
        r = self.run_plan("workflow_dispatch","true",mode="typo")
        self.assertEqual(r.returncode,2)
        self.assertIn("Invalid mode",r.stderr)

    def test_render_gate_and_no_bulk_engine_in_plan(self):
        j=self.workflow["jobs"]
        self.assertIn("github.ref == 'refs/heads/main'", j["plan"]["if"])
        self.assertFalse(any(s.get("with",{}).get("repository")=="kikiehhh/bayu-projek" for s in j["plan"]["steps"]))
        gate=j["render"]["if"]
        self.assertIn("needs.plan.result == 'success'",gate)
        self.assertIn("(needs.plan.outputs.task == 'produce' || needs.plan.outputs.task == 'both')",gate)
        self.assertIn("needs.voices.outputs.status == 'voiced'",gate)
        self.assertIn("needs.voices.outputs.status == 'backlog_full'",gate)
        self.assertNotIn("needs.voices.outputs.status == 'held'",gate)
        self.assertNotIn("needs.voices.outputs.status == 'review_deferred'",gate)

    def test_save_state_does_not_report_success_after_commit_failure(self):
        stub="""
git() {
  case "$1" in
    config|add|reset) return 0;;
    diff) return 1;;
    commit) return 73;;
    pull|push) echo unexpected-push; return 0;;
    *) return 93;;
  esac
}
sleep() { :; }
"""
        r=subprocess.run(["bash","-c",stub+SAVE_STATE],capture_output=True,text=True)
        self.assertEqual(r.returncode,73,r.stdout+r.stderr)
        self.assertNotIn("state saved",r.stdout)
        self.assertNotIn("unexpected-push",r.stdout)

    def test_shell_syntax(self):
        for s in (self.plan,SAVE_STATE,OVERLAY):
            r=subprocess.run(["bash","-n"],input=s,capture_output=True,text=True)
            self.assertEqual(r.returncode,0,r.stderr)

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    WORKFLOW=(root/".github/workflows/Nicol_yt.yml").read_text()
    SAVE_STATE=(root/"nicol_tools/save_state.sh").read_text()
    OVERLAY=(root/"nicol_tools/overlay_engine.sh").read_text()
    unittest.main()
