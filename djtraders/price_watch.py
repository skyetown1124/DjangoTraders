"""
Price watch: the products a customer buys whose price today differs from what they last paid.

  current_prices  - today's list price of every product still on sale (the database)
  price_changes   - for each product this customer has bought, the price on their most recent
                    order line against today's price, biggest change first

This is a comparison, not a model: nothing is learned or predicted. It answers a question a
customer often has before reordering ("has anything I buy gone up?") and gives an employee a
talking point before a call. Only this customer's own order lines are used.

The price compared is the line's unit_price before any discount. A discount is a deal on one
order, not the product's price, so leaving it out keeps "the price went up" meaning just that.
"""

import pandas as pd

from .models import Product

# region [WHY] a change has to be at least MIN_CHANGE_PERCENT
# Prices are stored as floats, so a price that has not really moved can differ in a far decimal
# place. Below half a percent is treated as unchanged, so the list only holds changes a person
# would notice.
# endregion
MIN_CHANGE_PERCENT = 0.5


def current_prices():
    """Today's unit price of every product still on sale (not discontinued, with a price), as a dict of name -> price."""
    rows = Product.objects.filter(discontinued=0, unit_price__isnull=False).values_list("product_name", "unit_price")
    return {name: float(price) for name, price in rows}


def price_changes(frame, prices):
    """
    One row per product in frame (one customer's order lines) that is still on sale and whose price has
    moved by at least MIN_CHANGE_PERCENT since the customer's most recent order of it, biggest change
    first (by size, up or down). Columns: product_name, last_ordered (the date), paid (the unit price
    on that order line), now (today's price), change (now - paid) and percent (change as a percent of paid).
    prices is current_prices(). An empty frame, or no changes, gives an empty table with those columns.
    """
    columns = ["product_name", "last_ordered", "paid", "now", "change", "percent"]
    if frame.empty:
        return pd.DataFrame(columns=columns)
    lines = frame[["order_id", "order_date", "product_name", "unit_price"]].copy()
    lines["unit_price"] = lines["unit_price"].astype(float)
    # The newest line of each product: sort by date (then order, for two orders on one day) and keep the last.
    latest = (lines.sort_values(["order_date", "order_id"])
              .groupby("product_name", as_index=False).last())
    latest = latest[latest["product_name"].isin(prices.keys()) & (latest["unit_price"] > 0)]
    if latest.empty:
        return pd.DataFrame(columns=columns)
    table = pd.DataFrame({
        "product_name": latest["product_name"].values,
        "last_ordered": latest["order_date"].values,
        "paid": latest["unit_price"].values,
        "now": [prices[name] for name in latest["product_name"]],
    })
    table["change"] = table["now"] - table["paid"]
    table["percent"] = table["change"] / table["paid"] * 100
    moved = table[table["percent"].abs() >= MIN_CHANGE_PERCENT]
    return (moved.assign(size=moved["percent"].abs())
            .sort_values(["size", "product_name"], ascending=[False, True])
            .drop(columns="size")
            .reset_index(drop=True))
