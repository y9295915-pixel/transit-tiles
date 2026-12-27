import csv
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from xml.etree import ElementTree as ET

from collect import query, transit_seconds
from tiles import grid, render

ROOT = Path(__file__).parent.resolve()


class Tests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/"example.json").read_bytes())
        self.when = datetime.fromisoformat(self.data["departure"])

    def test_grid(self):
        cells = list(grid(self.data,5))
        self.assertEqual(len(cells),4)
        self.assertEqual(cells[0][5:],(2,3,1.5))
        self.assertEqual(cells[-1][5:],(0,1,None))
        self.assertEqual(cells[-1][:2],(1,1))
        self.assertEqual(list(grid(self.data,50))[0][5:],(4,6,2.5))

    def test_wait_and_transfer(self):
        t = self.when.timestamp()
        routes = [{"from":{"departureTimestamp":t+a},"to":{"arrivalTimestamp":t+b}}
                  for a,b in [(-60,120),(60,900),(300,600)]]
        self.assertEqual(transit_seconds({"connections":routes},self.when),600)
        self.assertIsNone(transit_seconds({"connections":[]},self.when))
        for bad in [{},{"errors":["limit"],"connections":[]},{"connections":routes[:1]}]:
            with self.assertRaises(ValueError):
                transit_seconds(bad,self.when)

    @patch("collect.fetch")
    def test_api(self,fetch):
        a,b = ["A",47,8],["B",46,7]
        for snap in (10,501):
            fetch.side_effect = [{"connections":[]},{"code":"Ok","routes":[{"duration":300}],
                                 "waypoints":[{"distance":0},{"distance":snap}]}]
            if snap>500:
                with self.assertRaises(ValueError):
                    query(a,b,self.when)
            else:
                self.assertEqual(query(a,b,self.when)["car_s"],300)
                self.assertIn("from=47%2C8",fetch.call_args_list[0].args[0])
                self.assertIn("8,47;7,46",fetch.call_args_list[1].args[0])

    def test_bad_inputs(self):
        for km in [0,-1,float("nan"),0.001]:
            with self.assertRaises(ValueError):
                list(grid(self.data,km))
        row = self.data["routes"][0]
        for key,val in [("car_s",0),("car_s",None),("transit_s",-1),("transit_s",True),
                        ("origin",["x",100,0])]:
            with self.assertRaises(ValueError):
                list(grid(dict(self.data,routes=[dict(row,**{key:val})]),5))

    def test_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"输入.json"
            out = Path(tmp)/"out"
            self.data["routes"][0]["origin"][0] = "=<tag>&"
            src.write_text(json.dumps(self.data))
            cmd = [sys.executable,ROOT/"tiles.py",src,out]
            subprocess.run(cmd,check=True)
            svg = ET.parse(out/"map.svg")
            self.assertEqual(len(svg.findall("{*}g")),4)
            with (out/"cells.csv").open(encoding="utf-8-sig") as f:
                rows = list(csv.DictReader(f))
            self.assertTrue(rows[0]["origins"].startswith("'="))
            self.assertEqual(rows[-1]["median_ratio"],"")
            self.assertNotEqual(subprocess.run(cmd,capture_output=True).returncode,0)

    def test_palette(self):
        svg = render(list(grid(self.data,5)),self.data,5)
        for color in ["#53626c","#983340","#9d501e","#346997"]:
            self.assertGreaterEqual(svg.count(color),2)


if __name__ == "__main__":
    unittest.main()
