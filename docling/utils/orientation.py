# SPDX-FileCopyrightText: The Docling Contributors
# SPDX-License-Identifier: MIT

from typing import Optional, Tuple

from docling_core.types.doc import BoundingBox, CoordOrigin
from docling_core.types.doc.page import BoundingRectangle

CLIPPED_ORIENTATIONS = [0, 90, 180, 270]


def rotate_point(
    x: float, y: float, *, angle: int, im_size: Tuple[int, int]
) -> Tuple[float, float]:
    im_w, im_h = im_size
    angle = angle % 360
    if angle == 0:
        return (x, y)
    elif angle == 90:
        return (y, im_w - x)
    elif angle == 180:
        return (im_w - x, im_h - y)
    elif angle == 270:
        return (im_h - y, x)
    else:
        msg = (
            f"invalid orientation {angle}, expected values in:"
            f" {sorted(CLIPPED_ORIENTATIONS)}"
        )
        raise ValueError(msg)


def rotate_bounding_box(
    bbox: BoundingBox, angle: int, im_size: Tuple[int, int]
) -> BoundingRectangle:
    # The box is left top width height in TOPLEFT coordinates
    # Bounding rectangle start with r_0 at the bottom left whatever the
    # coordinate system. Then other corners are found rotating counterclockwise
    bbox = bbox.to_top_left_origin(im_size[1])
    left, top, width, height = bbox.l, bbox.t, bbox.width, bbox.height
    im_w, im_h = im_size
    angle = angle % 360
    if angle == 0:
        return BoundingRectangle.from_bounding_box(bbox)
    elif angle == 90:
        r_x0 = top + height
        r_y0 = im_w - left
        r_x1 = r_x0
        r_y1 = r_y0 - width
        r_x2 = r_x1 - height
        r_y2 = r_y1
        r_x3 = r_x2
        r_y3 = r_y0
    elif angle == 180:
        r_x0 = im_w - left
        r_y0 = im_h - (top + height)
        r_x1 = r_x0 - width
        r_y1 = r_y0
        r_x2 = r_x1
        r_y2 = r_y1 + height
        r_x3 = r_x0
        r_y3 = r_y2
    elif angle == 270:
        r_x0 = im_h - (top + height)
        r_y0 = left
        r_x1 = r_x0
        r_y1 = r_y0 + width
        r_x2 = r_x1 + height
        r_y2 = r_y1
        r_x3 = r_x2
        r_y3 = r_y0
    else:
        msg = (
            f"invalid orientation {angle}, expected values in:"
            f" {sorted(CLIPPED_ORIENTATIONS)}"
        )
        raise ValueError(msg)
    rectangle = BoundingRectangle(
        r_x0=r_x0,
        r_y0=r_y0,
        r_x1=r_x1,
        r_y1=r_y1,
        r_x2=r_x2,
        r_y2=r_y2,
        r_x3=r_x3,
        r_y3=r_y3,
        coord_origin=CoordOrigin.TOPLEFT,
    )
    return rectangle


def ocr_box_to_bounding_rectangle(
    bbox: BoundingBox,
    *,
    original_offset: Optional[BoundingBox] = None,
    scale: float,
    orientation: int,
    im_size: Tuple[int, int],
) -> BoundingRectangle:
    # box is in the top, left, height, width format, top left coordinates
    rect = rotate_bounding_box(bbox, angle=orientation, im_size=im_size)
    rect = BoundingRectangle(
        r_x0=rect.r_x0 / scale,
        r_y0=rect.r_y0 / scale,
        r_x1=rect.r_x1 / scale,
        r_y1=rect.r_y1 / scale,
        r_x2=rect.r_x2 / scale,
        r_y2=rect.r_y2 / scale,
        r_x3=rect.r_x3 / scale,
        r_y3=rect.r_y3 / scale,
        coord_origin=CoordOrigin.TOPLEFT,
    )
    if original_offset is not None:
        if original_offset.coord_origin is not CoordOrigin.TOPLEFT:
            msg = f"expected coordinate origin to be {CoordOrigin.TOPLEFT.value}"
            raise ValueError(msg)
        if original_offset is not None:
            rect.r_x0 += original_offset.l
            rect.r_x1 += original_offset.l
            rect.r_x2 += original_offset.l
            rect.r_x3 += original_offset.l
            rect.r_y0 += original_offset.t
            rect.r_y1 += original_offset.t
            rect.r_y2 += original_offset.t
            rect.r_y3 += original_offset.t
    return rect


def normalize_vertical_ocr_quad(
    quad: list[tuple[float, float]],
) -> list[tuple[float, float]]:
    # RapidOCR rotates tall crops (height >= 1.5 * width) before recognition,
    # but returns the corners of the original tall box. Reorder so that r0->r1
    # follows the reading direction (upward) instead of the short top edge.
    (x0, y0), (x1, y1), (x2, y2), _ = quad
    width = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
    height = ((x2 - x1) ** 2 + (y2 - y1) ** 2) ** 0.5
    if width > 0 and height >= 1.5 * width:
        return [quad[3], quad[0], quad[1], quad[2]]
    return quad


def ocr_quad_to_bounding_rectangle(
    quad: list[tuple[float, float]],
    *,
    original_offset: Optional[BoundingBox] = None,
    scale: float,
    orientation: int,
    im_size: Tuple[int, int],
) -> BoundingRectangle:
    # quad is 4 points (x, y) in top-left coordinates of the OCR'd image.
    points = [rotate_point(x, y, angle=orientation, im_size=im_size) for x, y in quad]
    rect = BoundingRectangle(
        r_x0=points[0][0] / scale,
        r_y0=points[0][1] / scale,
        r_x1=points[1][0] / scale,
        r_y1=points[1][1] / scale,
        r_x2=points[2][0] / scale,
        r_y2=points[2][1] / scale,
        r_x3=points[3][0] / scale,
        r_y3=points[3][1] / scale,
        coord_origin=CoordOrigin.TOPLEFT,
    )
    if original_offset is not None:
        if original_offset.coord_origin is not CoordOrigin.TOPLEFT:
            msg = f"expected coordinate origin to be {CoordOrigin.TOPLEFT.value}"
            raise ValueError(msg)
        rect.r_x0 += original_offset.l
        rect.r_x1 += original_offset.l
        rect.r_x2 += original_offset.l
        rect.r_x3 += original_offset.l
        rect.r_y0 += original_offset.t
        rect.r_y1 += original_offset.t
        rect.r_y2 += original_offset.t
        rect.r_y3 += original_offset.t
    return rect
