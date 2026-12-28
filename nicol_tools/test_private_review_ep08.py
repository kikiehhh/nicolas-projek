"""Offline guard tests. Full V9 renderer compatibility must pass separately."""
import ast
from copy import deepcopy
from pathlib import Path
import subprocess
import unittest
import yaml

try:
    import private_review_ep08 as r
except ImportError:
    from nicol_tools import private_review_ep08 as r

WORKFLOW = None
PINNED_HELPER = None
HASH = "ab"*32
MASTER = "cd"*32
BED = "drama_assets/score/fixture.mp3"

class PrivateReviewTests(unittest.TestCase):
    def setUp(self):
        self.cfg = {"repo":"kikiehhh/nicolas-projek","enabled":False,"upload_enabled":False,
                    "producer_enabled":True,"producer_judge":True,"producer_vision":True,"review_enabled":True,
                    "producer_max_fail_lines":0,"episode_min_seconds":300}
        self.ep = {"id":"ep08","owner_review_required":True,"scenes":[{"fixture":True}]}
        self.ledger = {"videos":[],"scheduled":[]}
        self.contract = {"schema":r.SCHEMA,"episode":"ep08","bayu_episode":"ep25","review_only":True,
                         "script_sha256":HASH,"approved_bayu_master_sha256":MASTER,"engine_commit":r.ENGINE,
                         "overlay_files":{p:HASH for p in set(r.REQUIRED_FILES)|{BED}},
                         "approved_horror_asset":BED}
        self.report = {"schema":"nicol-v9-components-v1","status":"pass","engine_commit":r.ENGINE,
                       "script_sha256":HASH,"gemini_requests":0,"passed":sorted(r.RULES)}

    def validate(self, episode="ep08", script=HASH, digest=HASH, master=MASTER):
        return r.verify_context(self.cfg,self.ep,self.ledger,self.contract,episode,script,digest,master)

    def test_exact_context_and_engine_pass(self):
        self.assertIs(self.validate(),self.contract)
        r.verify_engine(self.contract,r.ENGINE,lambda _:HASH)
        r.verify_component_report(self.report,self.contract)

    def test_no_bayu_approval_contract_or_owner_review_keeps_hold(self):
        self.contract = None
        with self.assertRaises(r.ReviewBlocked): self.validate()
        self.setUp()
        self.ep["owner_review_required"]=False
        with self.assertRaises(r.ReviewBlocked): self.validate()

    def test_wrong_episode_or_hash_rejected(self):
        for kwargs in ({"episode":"ep07"},{"script":"be"*32},{"digest":"de"*32},{"master":"ef"*32}):
            with self.assertRaises(r.ReviewBlocked): self.validate(**kwargs)

    def test_pause_and_qa_gates_fail_closed(self):
        for key,val in (("enabled",True),("upload_enabled",True),("producer_judge",False),("producer_vision",False),("review_enabled",False),("producer_enabled",False),("producer_max_fail_lines",1),("episode_min_seconds",299)):
            self.setUp()
            self.cfg[key]=val
            with self.assertRaises(r.ReviewBlocked): self.validate()

    def test_occupied_full_ledger_rejected_without_deletion(self):
        for key in ("videos","scheduled"):
            self.setUp()
            self.ledger[key]=[{"episode_id":"ep08"}]
            with self.assertRaises(r.ReviewBlocked): self.validate()
            self.assertEqual(self.ledger[key],[{"episode_id":"ep08"}])

    def test_missing_rule_hash_wrong_pin_or_unapproved_bed_rejected(self):
        self.contract["overlay_files"].pop("drama_yt.py")
        with self.assertRaises(r.ReviewBlocked):self.validate()
        self.setUp()
        self.contract["engine_commit"]="a"*40
        with self.assertRaises(r.ReviewBlocked):self.validate()
        self.setUp()
        self.contract["approved_horror_asset"]="drama_auto/episodes/ep08.json"
        with self.assertRaises(r.ReviewBlocked):self.validate()
        self.setUp()
        self.contract["overlay_files"]["../foo"]=HASH
        with self.assertRaises(r.ReviewBlocked):self.validate()

    def test_source_hash_or_rule_evidence_cannot_be_stale(self):
        for name in ("drama_yt.py",r.COMPONENT_TEST):
            with self.assertRaises(r.ReviewBlocked):
                r.verify_engine(self.contract,r.ENGINE,lambda p:"aa"*32 if p==name else HASH)
        with self.assertRaises(r.ReviewBlocked):
            r.verify_engine(self.contract,"a"*40,lambda _:HASH)
        for field,val in (("engine_commit","a"*40),("script_sha256",MASTER),("gemini_requests",1),("passed",[]),("status","hold")):
            invalid=deepcopy(self.report);invalid[field]=val
            with self.assertRaises(r.ReviewBlocked):r.verify_component_report(invalid,self.contract)

    def test_workflow_only_manual_main_read_only_ciphertext(self):
        w=yaml.load(WORKFLOW,Loader=yaml.BaseLoader)
        self.assertEqual(set(w["on"]),{"workflow_dispatch"})
        self.assertEqual(w["permissions"],{"contents":"read"})
        j=w["jobs"]["review"]
        self.assertEqual(j["if"],"github.ref == 'refs/heads/main'")
        self.assertEqual(j["concurrency"]["group"],"nicol-render")
        self.assertEqual(w["on"]["workflow_dispatch"]["inputs"]["episode"]["options"],["ep08"])
        engine=[s for s in j["steps"] if s.get("with",{}).get("repository")=="kikiehhh/bayu-projek"]
        self.assertEqual(engine[0]["with"]["ref"],r.ENGINE)
        for s in j["steps"]:
            self.assertFalse({"GH_TOKEN","YT_CLIENT_ID","YT_CLIENT_SECRET","YT_HORROR_REFRESH_TOKEN","LOKI_GDRIVE_REFRESH_TOKEN"}&set(s.get("env",{})))
            if s.get("run"):
                p=subprocess.run(["bash","-n"],input=s["run"],text=True,capture_output=True)
                self.assertEqual(p.returncode,0,p.stderr)
        uploads=[s for s in j["steps"] if s.get("uses","").startswith("actions/upload-artifact")]
        self.assertEqual(len(uploads),1)
        self.assertTrue(uploads[0]["with"]["path"].endswith("/bayu-review.tar.age"))
        self.assertEqual(uploads[0]["with"]["if-no-files-found"],"error")

    def test_pinned_review_helper_has_explicit_no_queue_and_full_short_gates(self):
        tree=ast.parse(PINNED_HELPER)
        func=next(x for x in tree.body if isinstance(x,ast.FunctionDef) and x.name=="produce_review_pair")
        calls=[x for x in ast.walk(func) if isinstance(x,ast.Call) and isinstance(x.func,ast.Attribute) and x.func.attr=="finish_episode"]
        self.assertEqual(len(calls),1)
        kw={k.arg:k.value.value for k in calls[0].keywords if isinstance(k.value,ast.Constant)}
        self.assertEqual(kw,{"offline":False,"make_short":True,"require_short":True,"queue_release":False})

if __name__=="__main__":
    root=Path(__file__).resolve().parents[1]
    WORKFLOW=(root/".github/workflows/nicol_review_ep08_private.yml").read_text()
    PINNED_HELPER=(root/"bayu_review_drive.py").read_text()
    unittest.main()
