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

    def test_shape_same_across_seasons(self):
        spring = bonsai.grow("sakura", "spring")
        winter = bonsai.grow("sakura", "winter")
        self.assertEqual(spring.segments, winter.segments)
        self.assertEqual(spring.style, winter.style)
        self.assertNotEqual(spring.leaves, winter.leaves)

    def test_words_pick_varied_styles(self):
        words = ["hello-world", "sakura", "orbit", "midnight", "ramen",
                 "willow", "comet", "harbor", "garden", "river",
                 "moonlight", "ember", "storm", "cloud", "stone"]
        styles = {bonsai.grow(w).style for w in words}
        self.assertGreaterEqual(len(styles), 6)

    def test_words_pick_varied_leaf_shapes(self):
        words = ["hello-world", "sakura", "orbit", "midnight", "ramen",
                 "willow", "comet", "harbor", "garden", "river"]
        shapes = {bonsai.grow(w).leaf_shape for w in words}
        self.assertGreaterEqual(len(shapes), 4)

    def test_canopy_heights_vary_at_a_glance(self):
        tops = []
        for word in ["hello-world", "sakura", "orbit", "midnight", "ramen"]:
            tree = bonsai.grow(word)
            tops.append(min(s.y1 for s in tree.segments))
        self.assertGreater(max(tops) - min(tops), 100)

    def test_pot_and_scene_vary_by_word(self):
        combos = {(bonsai.grow(w, "spring").pot_label,
                   bonsai.grow(w, "spring").scene)
                  for w in ("hello-world", "ramen", "sakura", "commit", "river")}
        self.assertGreaterEqual(len(combos), 4)
        # Same word, same pot in every season.
        pots = {bonsai.grow("ramen", s).pot_label for s in bonsai.SEASONS}
        self.assertEqual(len(pots), 1)

    def test_night_svg_has_moon_and_stars(self):
        svg = bonsai.to_svg(bonsai.grow("ramen", "spring"), night=True)
        self.assertIn("#f2ead2", svg)  # moon
        self.assertGreater(svg.count("#f5efdc"), 50)  # stars

    def test_new_styles_and_leaves_reachable(self):
        self.assertEqual(bonsai.grow("tsuru", "spring").style, "umbrella")
        self.assertEqual(bonsai.grow("yume", "spring").style, "forest")
        self.assertEqual(len(bonsai.grow("yume", "spring").bases), 4)
        self.assertEqual(bonsai.grow("kaze", "spring").leaf_shape, "heart")
        self.assertEqual(bonsai.grow("hikari", "spring").leaf_shape, "drop")

    def test_rarity_traits(self):
        gold = bonsai.grow("bonsai", "spring")
        self.assertTrue(gold.gold_pot)
        self.assertEqual(gold.rarity, "SSR")
        self.assertEqual(gold.pot_label, "金")
        variegated = bonsai.grow("sora", "spring")
        self.assertTrue(variegated.variegated)
        self.assertEqual(variegated.rarity, "SR")
        self.assertEqual(bonsai.grow("kanina", "spring").rarity, "UR")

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
