import math


def cos(a,b):

    if len(a) != len(b):
        raise ValueError("向量长度必须一致")

    up = 0
    for i, m in zip(a, b):
        up += i * m
    a1, a2 = 0, 0
    for i in a:
        a1 += i*i
    for m in b:
        a2 += m*m
    a1 = math.sqrt(a1)
    a2 = math.sqrt(a2)
    return up/(a1 * a2) if a1 * a2 else 0
if __name__ == '__main__':

    assert math.isclose(cos([1, 2], [2, 4]), 1.0, abs_tol=1e-9)
    assert cos([1, 0], [0, 1]) == 0.0
    assert cos([0, 0], [1, 1]) == 0.0
    try:
        cos([1, 2], [1]);
        assert False, "应该抛错"
    except ValueError:
        pass
    print("4/4")