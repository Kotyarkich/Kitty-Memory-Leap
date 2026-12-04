"""Swept contacts for ricocheting boss disks."""
import math


def box_contact(x, y, dx, dy, left, top, right, bottom, radius):
    """Return the first contact and outward normal for a circle's swept bounds."""
    if dx:
        near_x = ((left - radius if dx > 0 else right + radius) - x) / dx
        far_x = ((right + radius if dx > 0 else left - radius) - x) / dx
    elif left - radius < x < right + radius:
        near_x, far_x = -math.inf, math.inf
    else:
        return None
    if dy:
        near_y = ((top - radius if dy > 0 else bottom + radius) - y) / dy
        far_y = ((bottom + radius if dy > 0 else top - radius) - y) / dy
    elif top - radius < y < bottom + radius:
        near_y, far_y = -math.inf, math.inf
    else:
        return None
    entry = max(near_x, near_y)
    if not 0 <= entry <= min(1.0, far_x, far_y):
        return None
    if near_x > near_y:
        return entry, -1 if dx > 0 else 1, 0
    return entry, 0, -1 if dy > 0 else 1
