"""Automated tests for 3D hologram geometry and optional hand gesture tracker."""
from __future__ import annotations

import math
import unittest

from desktop.hand_tracker import HandGestureTracker, is_hand_tracking_available
from desktop.hologram_widget import (
    Vec3,
    build_edges,
    build_fibonacci_sphere,
    build_orbit_ring,
    project_3d,
    rotate_vec3,
)


class TestHologramAndHandTracker(unittest.TestCase):
    def test_fibonacci_sphere_unit_radius(self) -> None:
        nodes = build_fibonacci_sphere(36)
        self.assertEqual(len(nodes), 36)
        for v in nodes:
            mag = math.sqrt(v.x ** 2 + v.y ** 2 + v.z ** 2)
            self.assertAlmostEqual(mag, 1.0, places=5)

    def test_edges_and_orbit_ring(self) -> None:
        nodes = build_fibonacci_sphere(24)
        edges = build_edges(nodes, max_dist=0.85)
        self.assertGreater(len(edges), 0)

        ring = build_orbit_ring(radius=1.5, segments=32, tilt_x=0.4, tilt_z=0.2)
        self.assertEqual(len(ring), 33)

    def test_rotate_and_project_3d(self) -> None:
        p = Vec3(1.0, 0.0, 0.0)
        rot = rotate_vec3(p, yaw=math.pi / 2, pitch=0.0)
        self.assertAlmostEqual(rot.x, 0.0, places=5)
        self.assertAlmostEqual(rot.z, -1.0, places=5)

        sx, sy, depth = project_3d(Vec3(0.0, 0.0, 0.0), cx=200, cy=150, scale=100)
        self.assertEqual((sx, sy), (200.0, 150.0))
        self.assertAlmostEqual(depth, 1.0, places=5)

    def test_hand_tracker_safe_when_deps_missing(self) -> None:
        tracker = HandGestureTracker()
        state = tracker.get_state()
        self.assertFalse(state.active)
        self.assertEqual(state.hands_detected, 0)

        if not is_hand_tracking_available():
            ok, msg = tracker.start()
            self.assertFalse(ok)
            self.assertIn("pip install opencv-python mediapipe", msg)
        tracker.stop()


if __name__ == "__main__":
    unittest.main()
