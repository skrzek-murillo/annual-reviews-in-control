"""Geometric evaluations needed with and without screening.

N plans, a fraction p of which fail the geometric comparison. The screen catches
a fraction s of the failing plans before the first comparison and wrongly refers
a fraction a of the sound ones. One revision repairs a plan and is checked once.
Every proposal is screened before it is cut (E1), revised proposals included, so N(1+p)
screenings are needed. With no false rejection, the screen pays if its cost relative to
a comparison is below p*s/(1+p), the same number as the relative saving.
"""
from fractions import Fraction as F


def evaluations(N, p, s=0):
    return N * (1 + p * (1 - s))


def saving(p, s):
    return p * s / (1 + p)


def screenings(N, p):
    return N * (1 + p)


def cost_ratio_limit(p, s):
    return p * s / (1 + p)


if __name__ == '__main__':
    p, s = F(45, 60), F(39, 45)
    assert evaluations(60, p) == 105 and evaluations(60, p, s) == 66
    assert saving(p, s) == F(39, 105)
    assert screenings(60, p) == 105
    print('largest cost ratio, plate:', float(cost_ratio_limit(p, s)))
    print('plate:', float(saving(p, s)))
    for p in (F(1, 20), F(1, 10), F(1, 4), F(1, 2), F(3, 4), F(1)):
        print(float(p), *(round(100 * float(saving(p, x)), 1) for x in (F(1, 2), s, F(1))))
