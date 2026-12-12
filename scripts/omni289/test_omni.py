import json
import unittest
import omni


class OmniTests(unittest.TestCase):
    def test_layout(self):
        layers = list(omni.layout())
        self.assertEqual(layers[0]["cells"][0], 144)
        self.assertEqual([len(x["cells"]) for x in layers], [53,6,2,19,74,35,3,8,41,48])
        self.assertEqual(sorted(i for x in layers for i in x["cells"]), list(range(289)))

    def test_alias(self):
        self.assertEqual(omni.pack(" SMART "), omni.pack("Intelligent"))
        self.assertEqual(omni.resolve("smart")["members"], ["smart", "intelligent"])

    def test_reassemble(self):
        packet = json.loads(json.dumps(omni.pack("smart")))
        packet["records"].reverse()
        self.assertEqual(omni.unpack(packet), omni.resolve("intelligent"))

    def test_corrupt(self):
        for change in ("remove", "duplicate", "alter"):
            packet = json.loads(json.dumps(omni.pack("smart")))
            rows = packet["records"]
            if change == "remove":
                rows.pop()
            elif change == "duplicate":
                rows.append(rows[0])
            else:
                rows[0][1] ^= 1
            with self.assertRaises(ValueError):
                omni.unpack(packet)

    def test_untrusted_input(self):
        with self.assertRaises(ValueError):
            omni.resolve("smart; whoami")
        with self.assertRaises(ValueError):
            omni.index_groups({"a": ["a", "B"], "b": ["b"]})


if __name__ == "__main__":
    unittest.main()
