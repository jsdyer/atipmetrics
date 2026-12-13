import json, unittest
from pathlib import Path
class Comparison(unittest.TestCase):
    def test_return_totals_and_periods(self):
        data=json.loads((Path(__file__).resolve().parents[1]/'study.json').read_text())
        for k,expected in [('ca',[222807,236964,229764,202915]),('uk',[51507,52740,70475,83041])]:
            self.assertEqual([sum(r['rows'].values()) for r in data[k]],expected)
            self.assertTrue(all(r['source'].startswith('https://') for r in data[k]))
        self.assertEqual(data['uk'][3]['rows']['National Archives'],32575)
        self.assertEqual(data['ca'][3]['rows']['Immigration Refugees and Citizenship Canada'],168987)

