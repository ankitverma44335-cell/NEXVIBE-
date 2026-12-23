"""Interactive 3D crimson neural-sphere hologram rendered with pure Python + Tkinter."""
from __future__ import annotations

import math
import tkinter as tk
from dataclasses import dataclass

from desktop import theme


@dataclass(frozen=True)
class Vec3:
    x: float
    y: float
    z: float


def rotate_vec3(v: Vec3, yaw: float, pitch: float, roll: float = 0.0) -> Vec3:
    """Apply 3D Euler rotation (yaw around Y, pitch around X, roll around Z)."""
    # Yaw (Y axis)
    cy, sy = math.cos(yaw), math.sin(yaw)
    x1 = v.x * cy + v.z * sy
    y1 = v.y
    z1 = -v.x * sy + v.z * cy

    # Pitch (X axis)
    cp, sp = math.cos(pitch), math.sin(pitch)
    x2 = x1
    y2 = y1 * cp - z1 * sp
    z2 = y1 * sp + z1 * cp

    # Roll (Z axis)
    if roll != 0.0:
        cr, sr = math.cos(roll), math.sin(roll)
        x3 = x2 * cr - y2 * sr
        y3 = x2 * sr + y2 * cr
        return Vec3(x3, y3, z2)
    return Vec3(x2, y2, z2)


def project_3d(v: Vec3, cx: float, cy: float, scale: float, fov: float = 3.4) -> tuple[float, float, float]:
    """Perspective-project a 3D point onto 2D canvas coordinates plus depth factor."""
    depth = fov / max(0.5, fov + v.z)
    sx = cx + v.x * scale * depth
    sy = cy + v.y * scale * depth
    return sx, sy, depth


def build_fibonacci_sphere(count: int = 38) -> list[Vec3]:
    """Generate evenly distributed 3D nodes on a unit sphere for the neural core."""
    nodes: list[Vec3] = []
    golden_angle = math.pi * (3.0 - math.sqrt(5.0))
    for i in range(count):
        y = 1.0 - (i / float(max(1, count - 1))) * 2.0
        radius = math.sqrt(max(0.0, 1.0 - y * y))
        theta = golden_angle * i
        nodes.append(Vec3(math.cos(theta) * radius, y, math.sin(theta) * radius))
    return nodes


def build_edges(nodes: list[Vec3], max_dist: float = 0.72) -> list[tuple[int, int]]:
    """Connect nearby sphere nodes to create the glowing geodesic constellation."""
    edges: list[tuple[int, int]] = []
    n = len(nodes)
    for i in range(n):
        a = nodes[i]
        for j in range(i + 1, n):
            b = nodes[j]
            d = math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2)
            if d <= max_dist:
                edges.append((i, j))
    return edges


def build_orbit_ring(radius: float, segments: int, tilt_x: float, tilt_z: float) -> list[Vec3]:
    """Create a tilted 3D circular orbital ring."""
    pts: list[Vec3] = []
    for i in range(segments + 1):
        t = (i / segments) * math.tau
        p = Vec3(math.cos(t) * radius, 0.0, math.sin(t) * radius)
        pts.append(rotate_vec3(p, 0.0, tilt_x, tilt_z))
    return pts


_ORBIT_LABELS = [
    "CODING", "VOICE", "SYSTEM", "RESEARCH", "FILES", "SECURITY",
    "exec()", "RSA-4096", "SYNC", "0x1F", "HEAP:OK", "SHIELD",
]


class UltronHologramWidget:
    """Pure-Tkinter 3D crimson neural sphere with mouse drag/zoom, auto-mode & hand control."""

    def __init__(self, parent: tk.Widget, height: int = 330) -> None:
        self.canvas = tk.Canvas(
            parent,
            height=height,
            bg=theme.BG_ROOT,
            highlightbackground=theme.BORDER_GLOW,
            highlightthickness=1,
            cursor="fleur",
        )

        # Geometry precomputed once for low CPU usage on 4 GB RAM.
        self._nodes = build_fibonacci_sphere(36)
        self._edges = build_edges(self._nodes, max_dist=0.72)
        self._rings = [
            (build_orbit_ring(1.32, 44, 0.35, 0.25), 0.7, 0.15, theme.ACCENT_RED),
            (build_orbit_ring(1.50, 48, -0.55, -0.30), -0.55, 0.20, theme.ACCENT_RED_BRIGHT),
            (build_orbit_ring(1.68, 52, 1.05, 0.18), 0.42, -0.18, theme.ACCENT_RED_DARK),
            (build_orbit_ring(1.12, 38, -1.10, 0.55), -0.85, 0.30, theme.ACCENT_CORE),
        ]
        self._label_nodes = build_fibonacci_sphere(len(_ORBIT_LABELS))

        # Animation state
        self.yaw = 0.0
        self.pitch = 0.18
        self.zoom = 1.0
        self.auto_rotate = True
        self._pulse = 0.0
        self._drag_last: tuple[int, int] | None = None

        # Bind mouse/trackpad controls (always available, zero extra deps!)
        self.canvas.bind("<ButtonPress-1>", self._on_drag_start)
        self.canvas.bind("<B1-Motion>", self._on_drag_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_drag_end)
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)      # Windows
        self.canvas.bind("<Button-4>", lambda _e: self.adjust_zoom(0.10))  # Linux up
        self.canvas.bind("<Button-5>", lambda _e: self.adjust_zoom(-0.10))  # Linux down
        self.canvas.bind("<Double-Button-1>", lambda _e: self.reset_view())

    def reset_view(self) -> None:
        self.yaw = 0.0
        self.pitch = 0.18
        self.zoom = 1.0
        self.auto_rotate = True

    def adjust_zoom(self, delta: float) -> None:
        self.zoom = max(0.62, min(1.85, self.zoom + delta))

    def _on_drag_start(self, event: tk.Event) -> None:
        self._drag_last = (event.x, event.y)

    def _on_drag_move(self, event: tk.Event) -> None:
        if self._drag_last is None:
            return
        dx = event.x - self._drag_last[0]
        dy = event.y - self._drag_last[1]
        self._drag_last = (event.x, event.y)
        self.yaw += dx * 0.012
        self.pitch = max(-1.35, min(1.35, self.pitch + dy * 0.012))

    def _on_drag_end(self, _event: tk.Event) -> None:
        self._drag_last = None

    def _on_mouse_wheel(self, event: tk.Event) -> None:
        step = 0.08 if event.delta > 0 else -0.08
        self.adjust_zoom(step)

    def apply_hand_gesture(self, target_yaw: float, target_pitch: float, target_zoom: float) -> None:
        """Smoothly ease sphere orientation & zoom toward webcam hand gesture."""
        self.yaw += (target_yaw - self.yaw) * 0.25
        self.pitch += (target_pitch - self.pitch) * 0.25
        self.zoom += (target_zoom - self.zoom) * 0.22

    def step_and_draw(self, status_text: str = "AUTO ORBIT", mic_active: bool = False) -> None:
        """Advance one animation frame and redraw the 3D hologram sphere."""
        self._pulse += 0.14
        if self.auto_rotate and self._drag_last is None:
            self.yaw += 0.022
            self.pitch = 0.16 + math.sin(self._pulse * 0.35) * 0.14

        c = self.canvas
        c.delete("all")
        w = max(420, c.winfo_width())
        h = max(260, c.winfo_height())
        cx, cy = w * 0.5, h * 0.50
        base_scale = min(w, h) * 0.26 * self.zoom
        pulse = (math.sin(self._pulse) + 1.0) / 2.0

        # Subtle HUD corner brackets
        b_col = theme.ACCENT_BLUE if not mic_active else theme.ACCENT_RED_BRIGHT
        s = 16
        c.create_line(10, 10 + s, 10, 10, 10 + s, 10, fill=b_col, width=2)
        c.create_line(w - 10 - s, 10, w - 10, 10, w - 10, 10 + s, fill=b_col, width=2)
        c.create_line(10, h - 10 - s, 10, h - 10, 10 + s, h - 10, fill=b_col, width=2)
        c.create_line(w - 10 - s, h - 10, w - 10, h - 10, w - 10, h - 10 - s, fill=b_col, width=2)

        # Top & bottom subtle holographic labels
        c.create_text(
            cx, 20, text="U L T R O N   B O S S",
            fill=theme.ACCENT_CORE, font=("Segoe UI", 10, "bold"),
        )
        c.create_text(
            w - 22, 20, anchor="e", text=f"◈ {status_text}  |  ZOOM {self.zoom:.2f}x",
            fill=theme.TEXT_SECONDARY, font=theme.FONT_SMALL,
        )

        # 1. Outer static targeting ring with tick marks
        outer_r = min(w, h) * 0.42
        c.create_oval(cx - outer_r, cy - outer_r, cx + outer_r, cy + outer_r, outline=theme.ACCENT_RED_DIM, width=1)
        for deg in range(0, 360, 15):
            rad = math.radians(deg) + self.yaw * 0.25
            r1 = outer_r - (7 if deg % 45 == 0 else 4)
            r2 = outer_r + 2
            c.create_line(
                cx + math.cos(rad) * r1, cy + math.sin(rad) * r1,
                cx + math.cos(rad) * r2, cy + math.sin(rad) * r2,
                fill=theme.ACCENT_RED if deg % 45 == 0 else theme.ACCENT_RED_DIM, width=1,
            )

        # 2. Tilted rotating 3D orbital rings
        for ring_pts, y_mult, p_mult, col in self._rings:
            projected = [
                project_3d(
                    rotate_vec3(pt, self.yaw * y_mult, self.pitch + self._pulse * p_mult * 0.2),
                    cx, cy, base_scale,
                )
                for pt in ring_pts
            ]
            coords: list[float] = []
            for sx, sy, _depth in projected:
                coords.extend((sx, sy))
            if len(coords) >= 4:
                c.create_line(*coords, fill=col, width=1.6, smooth=False)

        # 3. Geodesic neural sphere nodes & edges (scaled slightly to pulse)
        core_scale = base_scale * (0.64 + pulse * 0.05)
        proj_nodes = [
            project_3d(rotate_vec3(n, self.yaw, self.pitch), cx, cy, core_scale)
            for n in self._nodes
        ]

        # Back-to-front constellation edges
        for i, j in self._edges:
            x1, y1, d1 = proj_nodes[i]
            x2, y2, d2 = proj_nodes[j]
            avg_d = (d1 + d2) * 0.5
            color = theme.ACCENT_RED_BRIGHT if avg_d > 1.02 else (theme.ACCENT_RED if avg_d > 0.90 else theme.ACCENT_RED_DARK)
            c.create_line(x1, y1, x2, y2, fill=color, width=1)

        # Glowing central reactor heart (layered ovals for radiant white-hot core)
        r_outer = (22 + pulse * 6) * self.zoom
        r_mid = (13 + pulse * 4) * self.zoom
        r_hot = (6 + pulse * 2) * self.zoom
        c.create_oval(cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer, fill="#3d0512", outline=theme.ACCENT_RED, width=1)
        c.create_oval(cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid, fill=theme.ACCENT_RED_BRIGHT, outline="")
        c.create_oval(cx - r_hot, cy - r_hot, cx + r_hot, cy + r_hot, fill=theme.ACCENT_CORE, outline="")

        # Foreground node sparkles
        for sx, sy, depth in proj_nodes:
            nr = 1.6 + max(0.0, (depth - 0.80) * 4.5)
            col = theme.ACCENT_CORE if depth > 1.08 else (theme.ACCENT_RED_BRIGHT if depth > 0.95 else theme.ACCENT_RED)
            c.create_oval(sx - nr, sy - nr, sx + nr, sy + nr, fill=col, outline="")

        # 4. Floating 3D holographic telemetry labels orbiting the sphere
        for idx, text in enumerate(_ORBIT_LABELS):
            lp = self._label_nodes[idx]
            p3 = rotate_vec3(Vec3(lp.x * 1.48, lp.y * 1.15, lp.z * 1.48), -self.yaw * 0.65, self.pitch * 0.5)
            lx, ly, ld = project_3d(p3, cx, cy, base_scale)
            col = theme.ACCENT_CORE if ld > 1.06 else theme.TEXT_SECONDARY
            if ld > 0.82:
                c.create_text(lx, ly, text=text, fill=col, font=("Consolas", 7, "bold"))
