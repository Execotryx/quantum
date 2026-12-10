from fractions import Fraction

from tools.invsqrt_q36_phase_transport import classical_trace, load_counter, transport


def test_guarded_transport_fences_only_the_intersecting_outcome():
    counter = load_counter()
    program = counter.Program("""
        HMR q8 b0
        HMR q9 b1
        CCX q0 q1 q2 if b0
        CX q2 q3 if b0
        CCX q3 q4 q5 if b1
        CZ q2 q4
        HMR q2 b2
        HMR q3 b3
    """)
    trace = classical_trace(counter, program.operations)

    def probability(guard):
        return counter.probability(guard)[0]

    assert transport(counter, probability, trace[2], trace[3:]) == {
        "isolated": Fraction(1, 4),
        "unresolved": Fraction(0),
        "CCX": Fraction(1, 4),
    }


def test_complementary_guard_keeps_transport_live():
    counter = load_counter()
    program = counter.Program("""
        HMR q8 b0
        CCX q0 q1 q2 if b0
        BIT_INVERT b0
        HMR q2 b1 if b0
    """)
    trace = classical_trace(counter, program.operations)
    result = transport(counter, lambda guard: counter.probability(guard)[0], trace[1], trace[2:])
    assert result == {"isolated": Fraction(0), "unresolved": Fraction(1, 2)}
