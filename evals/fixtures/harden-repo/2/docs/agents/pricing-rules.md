# Pricing rules

1. Money is a whole number of cents everywhere. Never a float.
2. A coupon comes off the subtotal before tax is worked out.
3. A coupon can never push the taxable amount below zero.
4. Tax rates are in basis points (825 means 8.25 %). Round half up to the cent, once, at
   the very end.
