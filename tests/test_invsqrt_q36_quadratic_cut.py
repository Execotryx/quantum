from itertools import combinations

from tools.invsqrt_q36_quadratic_cut import binary_relations, evaluate, relation_options


def test_relation_options_recovers_a_single_product_from_the_other_wires() -> None:
    # These are the four rows of the truth table for c = a & b.
    planes = [0b1111, 0b1010, 0b1100, 0b1000]
    pairs = list(combinations(range(3), 2))
    columns = [*planes, *[planes[left + 1] & planes[right + 1] for left, right in pairs]]
    _, relations = binary_relations(columns)
    best, joint = relation_options(relations, 3, pairs)
    count, relation = best[2]
    assert count == 1
    assert evaluate(relation, planes, pairs) == 0
    assert set(best) == {2}
    assert not any(len(options) >= 2 for options in joint.values())
