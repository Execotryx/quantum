from tools.chem_b128_endpoint_controls import affine_basis, pair_directions, product_directions


def test_fixed_endpoint_product_accepts_only_the_joint_truth_function():
    # Each nibble is a four-point endpoint. Both must produce the same AND.
    address_bit, other_bit = 0xAA, 0xCC
    stable_and = 0x88
    free = affine_basis([0xFF, address_bit, other_bit])
    target = affine_basis([0xFF, address_bit, other_bit, stable_and])

    assert len(product_directions(address_bit, [other_bit], target, free)) == 1
    assert product_directions(address_bit, [0x0C], target, free) == set()


def test_product_pair_with_a_matching_quotient_writes_one_direction():
    a, b, c, d = (sum(((row >> bit) & 1) << row for row in range(16)) for bit in range(4))
    full = (1 << 16) - 1
    free = affine_basis([full, a, b, c, d])
    target = affine_basis([full, a, b, c, d, (a & b) ^ (c & d)])

    assert pair_directions({a, b, c, d}, target, free)["one_or_two_product_rank"] == 1
