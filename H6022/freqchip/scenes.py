"""Offline A302 structural decoder for controller 1.00.14.

Input starts AFTER reassembled A3 02. This validates record boundaries, not
optical behavior or every renderer constraint. Unknown bits remain lossless.
"""


def parse_abstract_areas(program: bytes) -> list[dict]:
    """Decode length-delimited areas; ignore transport padding after last area.

    Layout sources: 01019422..01019588; consumers 01019680, 0101A394,
    0101A794, 0101A9DC, 01019E34 and 0101AF7C in the secondary image.
    """
    program = bytes(program)
    if not program or len(program) > 512 or program[0] > 10:
        raise ValueError("expected an area count <=10 and at most 512 bytes")
    result = []
    cursor = 1
    for _ in range(program[0]):
        if cursor >= len(program):
            raise ValueError("missing area length")
        end = cursor + 1 + program[cursor]
        if end > len(program):
            raise ValueError("truncated area")
        area = program[cursor + 1:end]
        if len(area) < 6 or area[1] > 3:
            raise ValueError("invalid area header")
        count = area[5]
        palette_control = 6 + count * 6
        if palette_control + 4 > len(area):
            raise ValueError("truncated brightness records or palette header")
        colors = area[palette_control + 3]
        palette_end = palette_control + 4 + colors * 3
        # Two three-byte motion records, priority, joint kind/count, schedule.
        if palette_end + 10 > len(area):
            raise ValueError("truncated palette or animation trailer")
        joint_start = palette_end + 7
        joint_count = area[joint_start + 1]
        schedule_offset = joint_start + (3 if joint_count else 2)
        if schedule_offset >= len(area):
            raise ValueError("truncated joint descriptor")
        envelopes = []
        for offset in range(6, palette_control, 6):
            high, low, shape, transition, high_hold, low_hold = area[offset:offset + 6]
            envelopes.append(dict(high=high, low=low, shape=shape,
                                  transition=transition, high_hold=high_hold,
                                  low_hold=low_hold))
        result.append(dict(
            raw=area,
            partition_count=area[0] >> 4,
            partition_start=area[0] & 15,
            pattern=area[1],
            pattern_parameter=int.from_bytes(area[2:4], "big"),
            brightness_mode=area[4] & 15,
            brightness_curve=area[4] >> 4,
            envelopes=envelopes,
            palette_mode=area[palette_control] & 15,
            palette_control_raw=area[palette_control],
            palette_transition=area[palette_control + 1],
            palette_hold=area[palette_control + 2],
            palette=tuple(tuple(area[p:p + 3]) for p in range(
                palette_control + 4, palette_end, 3)),
            pattern_motion=tuple(area[palette_end:palette_end + 3]),
            area_motion=tuple(area[palette_end + 3:palette_end + 6]),
            priority=area[palette_end + 6],
            joint_kind=area[joint_start],
            joint_count=joint_count,
            joint_selector=area[joint_start + 2] if joint_count else None,
            schedule=area[schedule_offset],
            extension=area[schedule_offset + 1:],
        ))
        cursor = end
    return result
