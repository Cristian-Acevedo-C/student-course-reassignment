import copy
import csv
import json
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from audit import score
from engine import Problem, State, construct, improve, select
from run import HERE, PILOT, ROOT, leer_instancia, seed


class First:
    def choice(self, values):
        return values[0]


class SelectionTest(unittest.TestCase):
    def test_global_window_and_ranked_admissibles(self):
        class Fixture:
            def eligible(self, i, c):
                return i != 1
            def priority(self, i, c):
                return i
        state = Fixture()
        self.assertEqual(select(state,[1,2,3,4],1,"F2",First()),2)
        self.assertEqual(select(state,[1,2,3,4],1,"K2",First()),4)
        self.assertIsNone(select(state,[1],1,"F3",First()))

    def test_independent_streams(self):
        self.assertNotEqual(seed(1,"construct","i",1),seed(1,"improve","i",1))
        other = subprocess.check_output([sys.executable,"-c","from run import seed; print(seed(1,'improve','i',1))"],cwd=HERE,text=True)
        self.assertEqual(seed(1,"improve","i",1),int(other))


class AuditTest(unittest.TestCase):
    def setUp(self):
        self.fixture = dict(estudiantes={i:dict(origen="O",genero="F",k=i%2) for i in range(1,5)},
                            cursos=[1,2],capacidad={1:2,2:2},separaciones=[],grupos_genero=["F"],
                            delta_genero=0,alpha={"O":1},preferencias={1:[2],2:[1],3:[1],4:[]},
                            criterios=["k"],niveles=[0,1])
        self.assignment = {1:1,2:1,3:2,4:2}

    def test_directed_preferences_and_counts(self):
        self.assertEqual(score(self.fixture,self.assignment)["fo_scaled"],4)

    def test_each_hard_constraint(self):
        for key,value,warning in [("capacidad",{1:1,2:2},"capacity"),("separaciones",[(1,2)],"separation"),
                                  ("alpha",{"O":3},"origin")]:
            inst = dict(self.fixture,**{key:value})
            with self.subTest(key=key), self.assertRaisesRegex(ValueError,warning):
                score(inst,self.assignment)
        inst = copy.deepcopy(self.fixture)
        inst["estudiantes"][1]["genero"] = "M"
        with self.assertRaisesRegex(ValueError,"gender"):
            score(inst,self.assignment)
        for assignment in [{1:1},dict(self.assignment,extra=2),{**self.assignment,1:-1}]:
            with self.assertRaises(ValueError):
                score(self.fixture,assignment)


class EngineTest(unittest.TestCase):
    def test_golden_reference(self):
        p = Problem(leer_instancia(ROOT/"instancias"/(PILOT[0]+".txt")))
        a = construct(p,"D",37)
        self.assertEqual(score(p.raw,a.assignment)["fo"],17)
        self.assertEqual(a.assignment,construct(p,"D",999).assignment)
        m = improve(p,a.assignment,1,250000)
        self.assertEqual((m["tracked"],m["improvements"],m["lateral"]),(28,9,248))
        self.assertEqual(score(p.raw,m["assignment"])["fo_scaled"],m["tracked"])
        self.assertLessEqual(improve(p,a.assignment,7,1)["work"],1)

    def test_block_and_failure(self):
        p = Problem(leer_instancia(ROOT/"instancias"/(PILOT[1]+".txt")))
        runs = [construct(p,"courses",seed(20261126,"construct",1,PILOT[1],"courses",r,0)) for r in [1,2]]
        self.assertEqual(sorted(r.status for r in runs),["failure","ok"])
        for r in runs:
            if r.status=="failure":
                self.assertIsNone(r.assignment)
                self.assertEqual(r.blocks,r.transfers+1)
            else:
                score(p.raw,r.assignment)

    def test_timeout(self):
        p = Problem(leer_instancia(ROOT/"instancias"/(PILOT[0]+".txt")))
        self.assertEqual(construct(p,"D",1,deadline=0).status,"budget")
        r = construct(p,"D",1)
        m = improve(p,r.assignment,1,100,deadline=0)
        self.assertEqual(m["work"],0)
        self.assertEqual(m["assignment"],r.assignment)


class PipelineTest(unittest.TestCase):
    def run_cli(self,out,*args,check=True):
        return subprocess.run([sys.executable,str(HERE/"run.py"),str(out),*args],check=check,
                              capture_output=True,text=True)

    def test_array_resume_and_no_duplicates(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            args = ["--instances",*PILOT[:2],"--methods","D","K2","--reps","2"]
            self.run_cli(out,*args,"--index","0")
            self.assertNotEqual(self.run_cli(out,"--consolidate",check=False).returncode,0)
            self.run_cli(out,*args,"--index","1")
            self.run_cli(out,"--consolidate")
            old = (out/"individual.csv").read_bytes()
            self.run_cli(out,*args,"--workers","2")
            self.assertEqual(old,(out/"individual.csv").read_bytes())
            db = sqlite3.connect(out/(PILOT[0]+".sqlite"))
            with db:
                db.execute("DELETE FROM runs WHERE id=(SELECT min(id) FROM runs)")
            db.close()
            self.run_cli(out,*args)
            with (out/"individual.csv").open() as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows),6)
            self.assertEqual(len({(r["instance"],r["method"],r["rep"]) for r in rows}),6)
            self.assertNotEqual(self.run_cli(out,*args,"--seed","2",check=False).returncode,0)

    def test_multistart(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d)
            self.run_cli(out,"--stage","2","--instances",PILOT[0],"--methods","courses",
                         "--starts","1","2","4","--reps","1","--budgets","work","--work","100")
            with (out/"individual.csv").open() as f:
                rows = sorted(csv.DictReader(f),key=lambda r:int(r["A"]))
            self.assertEqual(len(rows),3)
            self.assertEqual(len({r["improvement_seed"] for r in rows}),1)
            for a,b in zip(rows,rows[1:]):
                self.assertLessEqual(float(b["entry_fo"]),float(a["entry_fo"]))
                self.assertEqual(json.loads(b["construction_seeds"])[:int(a["A"])],json.loads(a["construction_seeds"]))
            self.assertTrue(all(float(r["fo"])<=float(r["entry_fo"]) for r in rows))


if __name__=="__main__":
    unittest.main()
