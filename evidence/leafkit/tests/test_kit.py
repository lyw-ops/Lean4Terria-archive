"""leafkit regression tests (stdlib unittest, no network, nothing outside the temp dir).
    python3 -I .lake/leafkit/tests/test_kit.py            fast: pure functions + `lk new` output + csc compile of the generated probe
    LEAFKIT_FULL=1 python3 -I .lake/leafkit/tests/test_kit.py   also: real `lk il` on a nested type, native capture + private Lean
                                                          build + replay of a generated worldgen-pass leaf (~1-2 min, needs the Steam install)
Each test names the defect it pins down (2026-11-20 first-batch leaf feedback)."""
import json, os, re, shutil, subprocess, sys, tempfile, unittest
from pathlib import Path
KITDIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(KITDIR)); sys.dont_write_bytecode = True
from kit import common, host, new, release, verify
LK = [str(KITDIR / "leafkit")]
FULL = os.environ.get("LEAFKIT_FULL") == "1"


def lk(*args, cwd=None):
    return subprocess.run([*LK, *args], cwd=cwd, capture_output=True, text=True)


class IlFileName(unittest.TestCase):
    """`lk il` crashed on nested type names: the output file name held '/' (and '<', '>')."""
    def test_nested_and_generated_names(self):
        n = host.il_filename("Terraria.WorldGen/<>c", "<AddPasses>b__285_1")
        self.assertNotRegex(n, r"[/<>\\]")
        self.assertEqual(n, "il-Terraria.WorldGen+__c._AddPasses_b__285_1.txt")

    def test_plain_names_unchanged(self):
        self.assertEqual(host.il_filename("Terraria.NPC", "AI_003_Fighters"), "il-Terraria.NPC.AI_003_Fighters.txt")

    @unittest.skipUnless(FULL, "needs the vanilla install (LEAFKIT_FULL=1)")
    def test_real_dump_of_nested_type(self):
        with tempfile.TemporaryDirectory(prefix="lk-il-") as d:
            r = lk("il", "Terraria.WorldGen/<>c", "<AddPasses>b__285_1", "--out", d)
            self.assertEqual(r.returncode, 0, r.stderr[-800:])
            out = Path(r.stdout.strip())
            self.assertTrue(out.is_file() and out.parent == Path(d).resolve(), r.stdout)
            text = out.read_text()
            self.assertIn("WorldGen/<>c::<AddPasses>b__285_1", text)     # the Dunes pass lambda
            self.assertIn("DunesBiome", text)


RESULTS = [{"name": f"d{i}", "status": "DETECTED"} for i in range(5)] + [
    {"name": "eq", "status": "SURVIVED"}, {"name": "hole1", "status": "SURVIVED"}, {"name": "hole2", "status": "SURVIVED"}]


class NegativesCounts(unittest.TestCase):
    """release counted declared holes as SURVIVED, verify counts them as HOLE: 'negatives claim SURVIVED=3 but results have 2'."""
    EQ = {"eq": {"why": "x"}}
    HOLES = {"hole1": "h", "hole2": "h"}

    def counts_in_verify(self):
        # what verify_negatives builds for the same results (norm_status + holes/equivalent rules)
        c = {}
        for r in RESULTS:
            st = "HOLE" if r["status"] == "SURVIVED" and r["name"] in self.HOLES else r["status"]
            c[st] = c.get(st, 0) + 1
        return c

    def test_release_counts_holes_separately(self):
        raw = {"total": 8, "DETECTED": 5, "SURVIVED": 3, "BUILD-FAILED": 0, "NOT-APPLIED": 0}
        got = release.release_counts(raw, RESULTS, self.EQ, self.HOLES)
        self.assertEqual((got["SURVIVED"], got["HOLE"], got["DETECTED"], got["total"]), (1, 2, 5, 8))
        self.assertEqual(raw["SURVIVED"], 3)                     # input not mutated

    def test_release_and_verify_agree(self):
        raw = {"total": 8, "DETECTED": 5, "SURVIVED": 3, "BUILD-FAILED": 0, "NOT-APPLIED": 0}
        claim = release.release_counts(raw, RESULTS, self.EQ, self.HOLES)
        vc = self.counts_in_verify()
        for k in ("total", "DETECTED", "SURVIVED", "HOLE"):
            self.assertEqual(verify.claim_count(k, 8, vc, False), claim[k], k)

    def test_no_holes_means_hole_zero(self):
        raw = {"total": 3, "DETECTED": 2, "SURVIVED": 1}
        got = release.release_counts(raw, [{"name": "a", "status": "DETECTED"}, {"name": "b", "status": "DETECTED"}, {"name": "eq", "status": "SURVIVED"}], self.EQ, {})
        self.assertEqual((got["SURVIVED"], got["HOLE"]), (1, 0))

    def test_old_release_survived_includes_holes(self):
        """RELEASE.json written before the fix (no HOLE key): SURVIVED = survivors incl. holes; must still match."""
        vc = self.counts_in_verify()                              # {'DETECTED': 5, 'SURVIVED': 1, 'HOLE': 2}
        self.assertEqual(verify.claim_count("SURVIVED", 8, vc, True), 3)
        self.assertEqual(verify.claim_count("SURVIVED", 8, vc, False), 1)

    def test_load_spec_marks_legacy_release(self):
        old = {"schema": "leafkit/1", "formalSources": [], "verify": {"replay": [], "negatives": {"results": "r.json"}},
               "negatives": {"total": 8, "DETECTED": 5, "SURVIVED": 3}}
        new_ = {**old, "negatives": {**old["negatives"], "SURVIVED": 1, "HOLE": 2}}
        for rel_, flag in ((old, True), (new_, False)):
            with tempfile.TemporaryDirectory(prefix="lk-rel-") as d:
                (Path(d) / "RELEASE.json").write_text(json.dumps(rel_))
                (Path(d) / "leaf.json").write_text(json.dumps({"driver": "Replay.lean"}))
                _, spec = verify.load_spec(Path(d))
                self.assertEqual(spec["negatives"]["survivedIncludesHoles"], flag)
                self.assertEqual(spec["negatives"]["claims"]["HOLE"], rel_["negatives"].get("HOLE"))


class FrozenSetups(unittest.TestCase):
    """Frozen-build setup JSONs that name the former repo alias resolve (after the move out of iCloud) to the LIVE .lake/build:
    negatives/verify/rebuild-control must resolve the alias and refuse any setup whose imports are not in its frozen directory."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="lk-setup-"))
        cls.alias = common.OLD_REPOS[0]                                     # e.g. ~/Documents/ChatGPT/Lean4Terria
        cls.live_art = str(common.LAKE / "build/lib/lean/Lean4Terria/World.olean")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def setup_file(self, d, arts, name="M.setup.json"):
        p = Path(d) / name; p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({"importArts": {"Lean4Terria.World": [[a] for a in arts]}}))
        return p

    def test_frozen_copy_is_accepted(self):
        d = self.tmp / "ok" / "frozen"; art = d / "build/lib/World.olean"; art.parent.mkdir(parents=True); art.write_text("x")
        self.assertEqual(common.check_setup(self.setup_file(d / "build/ir", [str(art)])), [])

    def test_old_alias_into_live_build_is_rejected(self):
        d = self.tmp / "alias" / "frozen"; (d / "build").mkdir(parents=True)
        art = self.live_art.replace(str(common.REPO), self.alias)          # spelled with the former path
        self.assertNotEqual(art, self.live_art)
        bad = common.check_setup(self.setup_file(d / "build", [art]))
        self.assertEqual([k for k, _ in bad], ["old-alias"])

    def test_resolved_live_path_and_outside_are_rejected(self):
        d = self.tmp / "live" / "frozen"; (d / "build").mkdir(parents=True)
        self.assertEqual([k for k, _ in common.check_setup(self.setup_file(d / "build", [self.live_art]))], ["live"])
        self.assertEqual([k for k, _ in common.check_setup(self.setup_file(d / "build", ["/usr/lib/Foo.olean"], "O.setup.json"))], ["outside-frozen"])

    def test_alias_that_resolves_into_the_frozen_dir_is_fine(self):
        """the alias is only a spelling: it is judged by where it resolves to, not by how it is written."""
        (KITDIR / "scratch").mkdir(exist_ok=True)
        base = Path(tempfile.mkdtemp(prefix="lk-setup-", dir=KITDIR / "scratch"))     # inside the repository: the alias maps onto it
        try:
            d = base / "frozen"; art = d / "a.olean"; d.mkdir(); art.write_text("x")
            spelled = str(art.resolve()).replace(str(common.REPO), self.alias, 1)
            self.assertNotEqual(spelled, str(art.resolve()))
            self.assertEqual(common.check_setup(self.setup_file(d, [spelled])), [])
        finally:
            shutil.rmtree(base, ignore_errors=True)

    def test_setup_without_frozen_dir_only_forbids_live_build(self):
        d = self.tmp / "ctl" / "build"; own = d / "import-artifacts/X.olean"; own.parent.mkdir(parents=True); own.write_text("x")
        self.assertEqual(common.check_setup(self.setup_file(d, [str(own)])), [])
        self.assertEqual([k for k, _ in common.check_setup(self.setup_file(d, [self.live_art], "B.setup.json"))], ["live"])

    def test_leaf_scan_and_refusal(self):
        leaf = self.tmp / "leaf"; self.setup_file(leaf / "build/ctl1", [self.live_art]); self.setup_file(leaf / "build/ctl2", [str(leaf / "x.olean")])
        n, bad, ex = common.leaf_setup_problems(leaf)
        self.assertEqual((n, bad), (2, 1))
        with self.assertRaises(SystemExit) as cm:
            common.require_frozen_setups(leaf, "negatives")
        self.assertIn("negatives", str(cm.exception)); self.assertIn("LIVE", str(cm.exception))
        clean = self.tmp / "clean"; self.setup_file(clean / "build/c", [str(clean / "x.olean")])
        self.assertEqual(common.require_frozen_setups(clean, "negatives"), 1)

    def test_cli_setup_audit_exit_code(self):
        leaf = self.tmp / "cli"; self.setup_file(leaf / "b", [self.live_art])
        self.assertEqual(lk("setup-audit", str(leaf)).returncode, 1)
        self.assertEqual(lk("setup-audit", str(self.tmp / "clean")).returncode, 0)

    def test_negatives_and_rebuild_control_refuse_before_doing_anything(self):
        from kit import negatives, gc
        leaf = self.tmp / "refuse"; self.setup_file(leaf / "b", [self.live_art])
        for fn, args in ((negatives.run, (leaf, {}, "n1")), (gc.rebuild_control, (leaf, "x"))):
            with self.assertRaises(SystemExit) as cm:
                fn(*args)
            self.assertIn("setup JSON", str(cm.exception))
        self.assertFalse((leaf / "negatives").exists())


class NewWorldgenPass(unittest.TestCase):
    """`lk new --family worldgen-pass:<pass>` used to emit a TODO probe (NotImplemented) and an incompatible driver."""
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="lk-wg-"))
        cls.leaf = cls.tmp / "wg"
        r = lk("new", "wg", "--family", "worldgen-pass:Sand Patches", "--dir", str(cls.leaf), "--json")
        assert r.returncode == 0, r.stderr
        cls.out = json.loads(r.stdout)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def test_files_and_pass_name(self):
        for f in ("Probe.cs", "ProbeLeaf.cs", "make_probe.py", "Replay.lean", "gen_cases.py", "leaf.json", "negatives.json"):
            self.assertTrue((self.leaf / f).is_file(), f)
        self.assertIn('const string PassUnderTest = "Sand Patches";', (self.leaf / "ProbeLeaf.cs").read_text())
        self.assertNotIn("NotImplemented", (self.leaf / "Probe.cs").read_text())
        self.assertNotIn("TODO pass name", (self.leaf / "Probe.cs").read_text())

    def test_probe_is_host_plus_leaf_and_make_probe_reproduces_it(self):
        gen = (KITDIR / "templates/WorldGenPass.cs").read_text()
        probe = (self.leaf / "Probe.cs").read_text()
        self.assertTrue(probe.startswith(gen))
        self.assertEqual(probe, gen + "\n" + (self.leaf / "ProbeLeaf.cs").read_text())
        before = probe
        (self.leaf / "Probe.cs").write_text("stale")
        r = subprocess.run([sys.executable, "-I", str(self.leaf / "make_probe.py")], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual((self.leaf / "Probe.cs").read_text(), before)

    def test_capture_constraint_single_file_with_usings_first(self):
        probe = (self.leaf / "Probe.cs").read_text()
        self.assertEqual(len(re.findall(r"^using System;", probe, re.M)), 1)          # one using block (generic part only)
        self.assertRegex(probe, r"static void RunOriginal\(")
        self.assertRegex(probe, r"WgRunPass\(PassUnderTest, seed\)")
        spec = json.loads((self.leaf / "leaf.json").read_text())
        self.assertEqual(spec["probe"], "Probe.cs")
        self.assertIn("make_probe.py", spec["evidence"])

    def test_driver_reads_the_probe_record_format(self):
        d = (self.leaf / "Replay.lean").read_text()
        for key in ('"w0"', '"w1"', '"randAfter"', "FIRST MISMATCH"):
            self.assertIn(key, d)
        self.assertNotIn("tilesChecksum", d)                                           # the old fixture-world format
        self.assertNotRegex(d, r's!"[^"\n]*\{[^}\n]*\\"')                              # Lean 4.35: no quoted strings inside s! interpolation

    def test_never_overwrites(self):
        r = lk("new", "wg", "--family", "worldgen-pass:Sand Patches", "--dir", str(self.leaf))
        self.assertNotEqual(r.returncode, 0)

    @unittest.skipUnless(FULL, "native capture + Lean build (LEAFKIT_FULL=1)")
    def test_end_to_end_capture_build_replay(self):
        r = subprocess.run([sys.executable, "-I", "gen_cases.py"], cwd=self.leaf, capture_output=True, text=True); self.assertEqual(r.returncode, 0, r.stderr)
        r = lk("capture", str(self.leaf), "main", "--arch", "arm64"); self.assertEqual(r.returncode, 0, r.stdout + r.stderr[-1500:])
        cap = sorted((self.leaf / "captures").glob("main-arm64-*"))[-1]
        import gzip
        recs = [json.loads(l) for l in gzip.open(cap / "corpus.ndjson.gz", "rt")]
        self.assertGreaterEqual(len(recs), 1)
        for x in recs:
            self.assertIsNone(x.get("throws"), x.get("throws"))
            self.assertEqual(len(x["in"]["w0"]), x["in"]["w"]); self.assertEqual(len(x["out"]["w1"]), x["in"]["w"])
        self.assertTrue(any(x["in"]["w0"] != x["out"]["w1"] for x in recs), "the real pass changed nothing")
        r = lk("build", str(self.leaf), "b1"); self.assertEqual(r.returncode, 0, r.stdout[-500:] + r.stderr[-1500:])
        r = lk("replay", str(self.leaf), "b1")                                          # skeleton step = identity
        self.assertEqual(r.returncode, 1)
        self.assertIn("FIRST MISMATCH record 0: world:", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main(verbosity=2)
