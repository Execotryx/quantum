from tools.invsqrt_q36_sign_frame_audit import matched_frames, sign_frames


def test_pairs_complement_frames_with_same_controls_and_targets() -> None:
    def frame(wires: list[str], reverse: bool = False) -> list:
        result = []
        for wire in wires:
            pair = [("X", (wire,), None), ("CX", ("q8", wire), None)]
            result.extend(reversed(pair) if reverse else pair)
        return result

    before = frame(["q0", "q1", "q2", "q3"])
    after = frame(["q3", "q2", "q1", "q0"], reverse=True)
    body = [("CCX", ("q1", "q2", "q3"), None)]
    match = matched_frames(sign_frames(before + body + after))
    assert len(match) == 1
    assert (match[0][0][1], match[0][1][0]) == (8, 9)
    guarded = [("PUSH_CONDITION", (), "b0"), *before, *body, *after, ("POP_CONDITION", (), None)]
    assert sign_frames(guarded) == []
