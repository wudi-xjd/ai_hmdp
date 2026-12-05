import math


def cos(a,b):
    if len(a) != len(b):
        return 0
    up = 0
    for i,j in zip(a,b):
        up += i*j

    d1, d2 = 0, 0
    for n in a:
        d1 += n*n
    for m in b:
        d2 += m*m
    d = math.sqrt(d1)*math.sqrt(d2)
    return up/d if d  else 0

if __name__ == "__main__":
    print(cos([1, 2], [2, 4]))  # 1.0
    print(cos([1, 0], [0, 1]))  # 0.0，垂直
    print(cos([0, 0], [1, 1]))  # 0.0，不崩
    print(cos([1, 2], [0, 0]))  # 0.