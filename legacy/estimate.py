"""Archived desk estimate routine."""
def estimate(order, card):
    offers = [row for row in card['labs']
              if row['format'] == order['format']
              and row['max_frames'] >= order['frames']
              and row['days'] < order['due_days']]
    if not offers:
        return None
    selected = min(offers, key=lambda row: (row['setup_cents'], row['days']))
    return {'lab': selected['lab'],
            'cents': selected['setup_cents'] + order['frames'] * selected['frame_cents']}
