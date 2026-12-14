# Shift notebook findings

Run `python -m pytest -q tests/test_pricing.py -k "carla or idris or may or noor"` from the source root with the pinned dependencies. Each case calls the original legacy/estimate.py and the replacement. Inputs below are constructed demonstrations based on the examples. The original shift's full orders and cards were unavailable.

## Carla

The old filter at line 6 requires days strictly less than the deadline. A 120-frame 16mm order due in one day has one eligible offer, RILL at one day. The original gives None. The replacement accepts equality and quotes 320 cents.

## Idris

Line 9 sorts by setup and turnaround before the selected price is calculated. At 350 frames of 35mm and four days both offers fit. MICA costs 100 + 350 × 4 = 1500 cents. LUNE costs 300 + 350 × 1 = 650 cents. The old quote selects MICA. Using the full cost saves 850 cents on this example.

## May

Duplicate the MICA offer under lab code LUNE with all other values equal. The old sort key omits lab code. Reversing the two input rows changes the winner from MICA to LUNE. Both cost 580 cents for 120 frames. The new tie breaker selects LUNE in either order.

## Noor

The capacity comparison at line 5 already includes the exact limit. Keep the example capacities of 400 and 800 and set the frame charges to 1 and 2 cents respectively, with a four-day deadline. At 400 frames both algorithms choose MICA for 500 cents. At 450 only LUNE fits and both quote 1200. The old function has no studio or order history input. Previous work does not establish eligibility for a longer reel. Capacity is a possible explanation. The historical cause is unresolved without the actual order and offer data.
