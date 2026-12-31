import unittest

from us_zones import STATES, build, encode, inside, polygons


def square(x, y, size, hole=False):
    ring = [(x, y), (x, y + size), (x + size, y + size), (x + size, y), (x, y)]
    return ring[::-1] if hole else ring


def decode(line):
    values, n, bits = [], 0, 0
    for char in line:
        k = ord(char) - 63
        n |= (k & 31) << bits
        bits += 5
        if k < 32:
            values.append(~(n >> 1) if n & 1 else n >> 1)
            n = bits = 0
    y = x = 0
    ring = []
    for i in range(0, len(values), 2):
        y, x = y + values[i], x + values[i + 1]
        ring.append((x / 1000, y / 1000))
    return ring


def records():
    states = sorted(STATES)
    for n in range(4000):
        yield {"STATE": states[n % 51], "ZONE": f"{n // 51:03}"}, [square(-100, 40, 1)]


class ZoneChecks(unittest.TestCase):
    def test_an_outline_survives_encoding(self):
        self.assertEqual(decode(encode(square(-119.5, 37.25, 1))), square(-119.5, 37.25, 1))

    def test_an_enclave_stays_out_of_the_zone_around_it(self):
        [[outer, hole]] = polygons([square(-120, 37, 1), square(-119.6, 37.4, 0.2, True)])
        self.assertTrue(inside((-119.5, 37.5), decode(outer)))
        self.assertTrue(inside((-119.5, 37.5), decode(hole)))
        self.assertFalse(inside((-119.9, 37.1), decode(hole)))

    def test_a_tiny_piece_is_dropped_unless_it_is_the_whole_zone(self):
        self.assertEqual(len(polygons([square(-120, 37, 1), square(-110, 37, 0.005)])), 1)
        self.assertEqual(len(polygons([square(-110, 37, 0.005)])), 1)

    def test_records_of_one_zone_are_joined_and_territories_left_out(self):
        extra = [
            ({"STATE": "AK", "ZONE": "000"}, [square(-90, 40, 1)]),
            ({"STATE": "PR", "ZONE": "001"}, [square(-66, 18, 1)]),
        ]
        zones = build([*records(), *extra])
        self.assertEqual(len(zones), 4000)
        self.assertEqual(len(zones["AKZ000"]), 2)

    def test_an_incomplete_file_stops_the_build(self):
        rows = list(records())
        for broken in (
            rows[:3000],
            [r for r in rows if r[0]["STATE"] != "WY"],
            [*rows, ({"STATE": "WY", "ZONE": "999"}, [])],
        ):
            with self.assertRaises(ValueError):
                build(broken)


if __name__ == "__main__":
    unittest.main()
