"""The maintainer barred-strings scan keeps its own copy of the fold and of the word-edge rule,
so that it runs alone. This pins that the copies give the same answer as `track-record barred`
for each single code point. It does not try a long run of combining marks, which the scan cuts
short and `barred` does not."""

import os
import unittest

from ci import barred_strings


class FoldAgreementCase(unittest.TestCase):
    def test_every_code_point_folds_and_bounds_as_the_package_does(self):
        import sys
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__))), "src"))
        from career_track_record import barred
        folds, edges = [], []
        # Planes 0 to 3 and plane 14 hold every assigned character; surrogates are skipped.
        for point in list(range(0xD800)) + list(range(0xE000, 0x40000)) + list(
                range(0xE0000, 0xE1000)):
            ch = chr(point)
            text = "a" + ch + " b" + ch
            if barred_strings.prepare(text) != barred.prepare(text):
                folds.append(point)
            if barred_strings._is_boundary(ch) != barred._is_boundary(ch):
                edges.append(point)
        # ci/hygiene.py asks for a fixed message here, so the first differing code points are
        # named in the subTest label instead.
        with self.subTest(folds=folds[:5], edges=edges[:5]):
            self.assertTrue((folds[:5], edges[:5]) == ([], []),
                            "the scan and barred differ on a code point")


if __name__ == "__main__":
    unittest.main()
