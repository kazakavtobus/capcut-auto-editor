import random
import unittest
from montage_planner import random_cut_ends, montage_order, montage_offsets

class MontagePlannerTests(unittest.TestCase):
    def test_exact_coverage_and_bounds(self):
        for total in (1_500_000, 3_500_000, 4_000_000, 5_000_000, 7_000_000, 23_123_456, 180_000_000):
            for seed in range(25):
                cuts = random_cut_ends(total, [2_450_000, 5_100_000], random.Random(seed))
                self.assertEqual(cuts[-1], total)
                lengths = [b-a for a,b in zip([0]+cuts, cuts)]
                self.assertTrue(all(0 < d <= 3_000_000 for d in lengths))
                if total >= 4_000_000:
                    self.assertTrue(all(d >= 2_000_000 for d in lengths))
    def test_varied_timing(self):
        self.assertGreater(len({tuple(random_cut_ends(24_000_000, rng=random.Random(i))) for i in range(20)}), 15)
    def test_full_pool_before_reuse(self):
        rows = [{'id': str(i), 'source': str(i%3)} for i in range(9)]
        order = montage_order(rows, 27, random.Random(2))
        for i in range(0, 27, 9):
            self.assertEqual(len(set(order[i:i+9])), 9)
        self.assertTrue(all(a != b for a,b in zip(order, order[1:])))
    def test_two_sources(self):
        rows = [{'id':'a','source':'A'}, {'id':'b','source':'B'}]
        order = montage_order(rows, 12, random.Random(5))
        self.assertTrue(all(a != b for a,b in zip(order, order[1:])))
        with self.assertRaises(ValueError):
            montage_order(rows[:1], 3)
    def test_valid_offsets(self):
        rows = [{'duration_us':3_000_000},{'duration_us':5_000_000}]
        bounds = [2_000_000, 4_500_000, 7_500_000]
        order = [0,1,1]
        for seed in range(20):
            offsets = montage_offsets(rows, order, bounds, random.Random(seed))
            for idx,a,b,offset in zip(order,[0]+bounds,bounds,offsets):
                self.assertGreaterEqual(offset,0)
                self.assertLessEqual(offset+b-a,rows[idx]['duration_us'])

if __name__ == '__main__':
    unittest.main()
