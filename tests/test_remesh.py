import unittest

from foldspec import SpecError, continuity, material_position


def mesh(points, triangles):
    return {
        'vertices': [{'uvMm': list(p)} for p in points],
        'faces': [{'vertices': list(t)} for t in triangles],
    }


class RemeshContinuityTests(unittest.TestCase):
    def setUp(self):
        self.points = [(0, 0), (10, 0), (10, 10), (0, 5)]
        self.a = mesh(self.points, [(0, 1, 2), (0, 2, 3)])
        self.b = mesh(self.points, [(0, 1, 3), (1, 2, 3)])
        self.flat = [[x, y, 0] for x, y in self.points]

    def test_crossing_retriangulation_preserves_planar_shape(self):
        continuity(self.a, self.flat, self.b, self.flat, 1e-9)

    def test_crossing_diagonal_disagrees_between_legacy_samples(self):
        positions = [[x, y, 0.001 if i % 2 == 0 else 0] for i, (x, y) in enumerate(self.points)]
        epsilon = 0.0009
        # Same vertex positions, including boundaries, but the old and new
        # diagonals cross at (10/3,10/3), not at an edge midpoint or centroid.
        for source, target in [(self.a, self.b), (self.b, self.a)]:
            for face in source['faces']:
                pts = [self.points[i] for i in face['vertices']]
                probes = pts + [tuple((p[k]+q[k])/2 for k in range(2)) for p, q in zip(pts, pts[1:]+pts[:1])]
                probes.append(tuple(sum(p[k] for p in pts)/3 for k in range(2)))
                for p in probes:
                    error = abs(material_position(source, positions, p)[2] - material_position(target, positions, p)[2])
                    self.assertLess(error, epsilon)
        with self.assertRaisesRegex(SpecError, 'E_CONTINUITY later-fold'):
            continuity(self.a, positions, self.b, positions, epsilon, path='later-fold')

    def test_subdivision_preserves_folded_embedding(self):
        refined = mesh(self.points+[(5, 5)], [(0, 1, 4), (1, 2, 4), (2, 3, 4), (3, 0, 4)])
        folded = [[x, y, float(i % 2)] for i, (x, y) in enumerate(self.points)]
        continuity(self.a, folded, refined, folded+[[5, 5, 0]], 1e-9)

    def test_same_triangulation_reordered_storage(self):
        order = [3, 1, 2, 0]
        reordered = mesh([self.points[i] for i in order], [(3, 1, 2), (3, 2, 0)])
        continuity(self.a, self.flat, reordered, [self.flat[i] for i in order], 1e-9, budget=[0])
        edited = [self.flat[i] for i in order]
        edited[0] = [0, 5, 0.01]
        with self.assertRaisesRegex(SpecError, 'E_CONTINUITY'):
            continuity(self.a, self.flat, reordered, edited, 1e-9, budget=[0])

    def test_budget_distinguishes_resource_limit_from_invalid_geometry(self):
        with self.assertRaisesRegex(SpecError, 'E_LIMIT'):
            continuity(self.a, self.flat, self.b, self.flat, 1e-9, budget=[0])
