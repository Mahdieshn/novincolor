"""Money rules.

Every amount in this project (database, API, admin) is an integer number of TOMAN.
Rial exists only at the edge: bank gateways and, maybe, feeds. Convert there with
these two functions and nowhere else, so a future change of the official unit
(rial redenomination) touches one file.
"""

RIAL_PER_TOMAN = 10


def toman_to_rial(amount):
    if not isinstance(amount, int) or isinstance(amount, bool):
        raise TypeError("Money must be an integer number of toman.")
    return amount * RIAL_PER_TOMAN


def rial_to_toman(amount):
    if not isinstance(amount, int) or isinstance(amount, bool):
        raise TypeError("Money must be an integer number of rial.")
    if amount % RIAL_PER_TOMAN:
        raise ValueError("Rial amount is not a whole number of toman.")
    return amount // RIAL_PER_TOMAN
