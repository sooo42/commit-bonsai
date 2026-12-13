import unittest
import xml.etree.ElementTree as ET

import bonsai


class TestGrow(unittest.TestCase):
    def test_same_seed_same_tree(self):
        self.assertEqual(bonsai.grow("hello-world"), bonsai.grow("hello-world"))

    def test_different_seed_different_tree(self):
        self.assertNotEqual(
            bonsai.grow("hello-world").segments,
            bonsai.grow("goodbye-world").segments,
        )

    def test_season_changes_tree(self):
        self.assertNotEqual(
            bonsai.grow("sakura", "spring").leaves,
            bonsai.grow("sakura", "winter").leaves,
        )

    def test_tree_has_branches_and_leaves(self):
        tree = bonsai.grow("ramen", "summer")
        self.assertGreater(len(tree.segments), 100)
        self.assertGreater(len(tree.leaves), 0)

    def test_unknown_season_rejected(self):
        with self.assertRaises(ValueError):
            bonsai.grow("x", "monsoon")

    def test_blank_seed_falls_back(self):
        self.assertEqual(bonsai.grow("  ").seed, "hello-world")


class TestRender(unittest.TestCase):
    def test_svg_is_valid_xml(self):
        svg = bonsai.to_svg(bonsai.grow("orbit", "autumn"))
        root = ET.fromstring(svg)
        self.assertTrue(root.tag.endswith("svg"))

    def test_ascii_has_pot_and_no_ansi_when_plain(self):
        art = bonsai.to_ascii(bonsai.grow("pixel"), color=False)
        self.assertIn("=", art)
        self.assertNotIn("\033[", art)

    def test_partial_growth_is_smaller(self):
        tree = bonsai.grow("willow")
        young = bonsai.to_ascii(tree, color=False, fraction=0.1)
        grown = bonsai.to_ascii(tree, color=False, fraction=1.0)
        self.assertLess(young.count("#"), grown.count("#"))


if __name__ == "__main__":
    unittest.main()
