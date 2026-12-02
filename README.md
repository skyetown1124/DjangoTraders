# DjangoTraders — Assignment 4

[![Open in GitHub Codespaces](https://github.com/codespaces/badge.svg)](https://codespaces.new/skyetown1124/DjangoTraders?ref=assignment-4)
[![DjangoTraders checks](https://github.com/skyetown1124/DjangoTraders/actions/workflows/ci.yml/badge.svg?branch=assignment-4)](https://github.com/skyetown1124/DjangoTraders/actions/workflows/ci.yml)

A Django site over the DjangoTraders (Northwind-style) PostgreSQL database, with pages for
customers, employees and suppliers, dashboards of charts, product recommendations, and an
assistant ("Ask" tab) that answers questions by calling tools.

This project contains:

- the course's Module 4 code,
- everything added in **Assignment 3** (merged back in; see [Assignment 3 features](#assignment-3-features)),
- the **Assignment 4** work (see [Assignment 4](#assignment-4)),
- one new feature, **Price Watch**, a card on the customer Dashboard (see [New feature: Price Watch](#new-feature-price-watch)).

---

## Setup

1. **Install the packages** (Python 3.12+):

   ```
   pip install -r requirements.txt
   ```

   `openpyxl` is needed by the supplier's Price Changes export (Assignment 3).

2. **Database.** The tables already exist; Django never migrates them (every model is
   `managed = False`). The connection is in `DjangoTraders/settings.py` under `DATABASES`, set to the
   class defaults: database `DjangoTraders`, user `postgres`, password `ISM672Python`, port `5432`
   (the same as the Codespace). On a computer whose PostgreSQL uses another password or port, change
   those two values there.

3. **Optional test data.** `test_data/edge_case_test_data.sql` adds a supplier, an employee
   and a customer with very little data, for checking how pages look at the edges. Running it
   twice is harmless; the DELETE statements at the bottom remove it.

4. **Language model** (for the assistant's AI features). Put `agent_settings.py` in the
   `DjangoTraders/` folder (next to `settings.py`) and paste your Cohere key into it. The end of
   `settings.py` reads it when the server starts, so nothing has to be typed in the terminal.
   **`agent_settings.py` holds your key, so it is not in this zip and must never be added to it**
   (it is listed in `.gitignore`). It sets these values; one already set in the terminal still wins:

   | Variable | Meaning |
   |---|---|
   | `AGENT_MODEL_URL` | the full `.../chat/completions` address (Cohere: `https://api.cohere.com/compatibility/v1/chat/completions`) |
   | `AGENT_MODEL_NAME` | the model, for example `command-r7b-12-2024` |
   | `AGENT_MODEL_KEY` | the API key |
   | `AGENT_MODEL_TIMEOUT` | seconds to wait for one reply (60 if not set) |

   Without them, the assistant still works: a typed question is matched to one tool by
   TF-IDF similarity, and the buttons run their tools directly. Only "Prepare me for a call",
   "Explain" and "Draft" need the model.

5. **Run it:**

   ```
   python manage.py runserver
   ```

   Then open <http://127.0.0.1:8000/djtraders/>.

## Run it in GitHub Codespaces

1. Open <https://codespaces.new/skyetown1124/DjangoTraders?ref=assignment-4> (or the badge above) and
   press **Create codespace**. GitHub offers an optional **AGENT_MODEL_KEY** secret: paste your Cohere
   key there to switch on the assistant's AI features, or leave it empty to run without them. (You can
   also set it later under GitHub **Settings → Codespaces → Secrets**, then restart the codespace.)
2. Wait for setup (the first time takes a few minutes: Postgres starts with the class data and the
   requirements install).
3. The site starts by itself in a terminal and port 8000 opens in your browser. If it does not, run
   `python manage.py runserver 0.0.0.0:8000` and open port 8000 from the **Ports** tab. (Plain
   `runserver` listens only on 127.0.0.1, which the Codespace's port forwarding cannot reach.)

The `.devcontainer/` folder does all of this, and `settings.py` works unchanged. The port is private:
only you, signed in to GitHub, can open it.

## Pipeline (GitHub Actions) and the smoke test

`.github/workflows/ci.yml` runs on every push and pull request, and by hand from the **Actions** tab
(**DjangoTraders checks → Run workflow**). It starts Postgres 16 with the class data (the same file
the Codespace loads), installs `requirements.txt`, and then checks, in order:

1. that `DjangoTraders/agent_settings.py` (your key) is **not** in the repository,
2. that every Python file compiles and every JavaScript file parses,
3. `python manage.py check`,
4. `python manage.py smoke_test`: every page and tab as the right user, the Assignment 3 dashboards,
   Price Changes and its Excel export, and the Assignment 4 tools by button and by typed question, the
   gaps range message, a customer being unable to see or call the employee tools, and the call brief
   with no language model.

The smoke test only reads; it needs no language model or key. Run it yourself, in the Codespace or on
your computer, with `python manage.py smoke_test`.

## Logging in

| Who | Page | Lands on |
|---|---|---|
| Employee | `/djtraders/login/` | their own page (`/djtraders/employees/me/`) |
| Customer | `/djtraders/customer-login/` | their own page (`/djtraders/customers/me/`) |
| Supplier | `/djtraders/supplier-login/` | their own page (`/djtraders/suppliers/me/`) |

Who may see what is decided in `djtraders/views/access.py`. In short: an employee may open
any customer or supplier, a manager may open any employee, and customers and suppliers only
see their own pages. A customer's Dashboard is closed to visitors who are not logged in
(`customer_dashboard_denied`, Assignment 3).

The light/dark toggle in the top bar works on every page and is remembered per browser.

---

## Pages and features

### Customer page (`customer_detail.html`)

| Tab | What it shows |
|---|---|
| **Dashboard** | Summary tiles; Revenue by Year and by Month (each with a Trend menu: straight line, random forest, 3-month average, or all three); Revenue by Category; Top Products; On Pace (this year's running total against last year's); Buy It Again, with Add to Order buttons that fill the cart; Price Watch (new feature) |
| **Recommendations** | You Might Also Like (pairs of products and their lift); Customers Like You (nearest neighbours by cosine similarity); Buy Again; Bought Together; Compared With Chance (the same method on shuffled orders) |
| **Customer Info** | the customer's record, with Edit for employees and the customer |
| **Order History** | every order, with a link to each |
| **Ask** | the assistant (employees and the customer only) |

### Employee page (`employee_detail.html`)

The **Dashboard** has the summary tiles, Revenue over Time with a Details table, Top
Customers, Revenue Breakdown, the Team Comparison chart and table, the Leaderboard (managers),
and the Assignment 3 cards: Category Mix against the team, Products That Stand Out, and
Buy-Again Calls (the overdue repeat products of the customers this employee handles). The
**Employee Info** tab shows the record; managers also see **Employees**.

### Supplier page (`supplier_detail.html`)

| Tab | What it shows |
|---|---|
| **Info**, **Order History**, **Product Revenue** | the supplier's record and sales |
| **Dashboard** | revenue by year, month and category; top products and top customers; a comparison with other suppliers; sales by country; seasonality; stock cover (how long each product's stock lasts at its recent rate of sale) |
| **Price Changes** | every product's price history in a grid with search, filters, two-level sort and expandable rows, plus **Export to Excel** of exactly the rows on screen |

### Cart and orders

An open cart lives in the session until **Place Order** writes it (`order_commit` in
`views/orders.py`): stock is re-checked, then the order, its lines and the stock change are saved
in one transaction, so either all of it is written or none. Buy It Again's Add to Order buttons and the
assistant's `add_to_cart` tool both put lines in the same cart.

---

## The assistant (Ask tab)

Everything the assistant may do is a **tool** in one registry, `djtraders/agent/tools.py`.
Each tool has a name, a description, typed arguments with limits, a list of roles that may use
it, and the function that runs. The customer is never an argument: the page's customer is
passed in by the view, so no question can reach another customer's data.

| Tool | Who | What it does | Technique |
|---|---|---|---|
| `my_top_products` | both | best-selling products by revenue | sum and sort |
| `my_spend_by_year` | both | revenue for each year | sum |
| `recommend_for_me` | both | new products that go with what they buy | association (lift) |
| `buy_again` | both | regular products past their usual gap | rule on dates |
| `my_recent_orders` | both | newest orders | sort |
| `forecast_my_spending` | both | monthly forecast: line, random forest or average | machine learning (supervised) |
| `my_segment` | both | which k-means group the customer is in | machine learning (unsupervised) |
| `unusual_orders` | both | orders far above the customer's average | rule (standard deviations) |
| `add_to_cart` | customer | proposes adding a product; nothing changes until Confirm | changes data |
| `suggest_for_customer` | employee | what to suggest to this customer | association (lift) |
| **`customers_like_this_one`** | employee | products similar customers buy that this one has not | machine learning (nearest neighbours) — **Assignment 4** |
| **`slowing_customers`** | employee | customers overdue by their own usual gap | rule on dates — **Assignment 4** |
| **`prepare_me_for_a_call`** | employee | a short brief written by the language model | the agent (AI) — **Assignment 4** |

`TOOLS_ON` at the top of `tools.py` switches each tool on or off. The registry and switches are exactly
the starter's: Assignment 4 does not allow adding, renaming or switching off any tool or button.

While the assistant works, the Answer card shows a **loader** (Requirement 3): three dots in the
customer, employee and supplier colours with a line of text a screen reader announces: "Preparing
the brief…" for the call brief, "The assistant is working…" otherwise. The answer or an error replaces it.

How a typed question is answered (`agent/__init__.py`): with a model set up, the **agent
loop** (`agent/planner.py`) lets the model ask for tools; each request is checked against the
registry and the tool's argument limits, run by our code, and its result sent back as plain
text. The model's final text is then **checked**: every number and product name in it must
appear in what the tools returned (`agent/writer.py`, `check_text`), and the page marks each
one found or not found. Without a model, one tool is chosen by similarity (`agent/matcher.py`).

---

## Assignment 3 features

Merged back into this project from the finished Assignment 3. Where to find them:

| Feature | Code |
|---|---|
| Customer dashboard cards (summary, category, top products) — Requirement 2 | `Customer` methods in `models.py` (Assignment 3 region); `customers/_customer_dashboard.html`; `dashboards/` partials |
| On Pace card — additional feature A | `Customer.pace_comparison`, `Customer.pace_plot`; `customers/_customer_on_pace.html` |
| Employee Category Mix and Products That Stand Out — Requirement 1 | `Employee.category_mix_plot`, `Employee.product_share_outliers` |
| Supplier Dashboard — additional feature B | `Supplier` methods in `models.py`; `views/suppliers.py`; `suppliers/_supplier_dashboard.html` |
| Price Changes tab and Excel export — additional feature C | `Supplier.price_history`, `filter_and_sort_prices`; `price_export.py`; `static/common/js/suppliers.js` |
| Buy It Again (customer) and Buy-Again Calls (employee) — Extra Credit 2 | `buy_again_rows` and `BUY_AGAIN_*` in `models.py`; `customers/_customer_buy_it_again.html`; `employees/_employee_buy_again.html` |
| Dashboard controls that reload one card | `views/controls.py` (checks every value); `ActivateChartControls` in `DjangoTraders.js` |
| Dark mode | `static/common/js/theme-init.js`; the "Dark mode" region of `DjangoTraders.js`; dark rules in `DjangoTraders.css` |
| Monthly chart that stops its trend at the last date with data | `monthly_chart` in `charts.py`, `data_horizon` in `models.py` |

**Two "buy again" cards, on purpose.** The Dashboard's *Buy It Again* (Assignment 3) and the
Recommendations tab's *Buy Again* (course code, `buy_again.py`) both use the customer's own
order dates but were built separately. Because both templates were originally called
`_customer_buy_again.html`, the Assignment 3 one is now `_customer_buy_it_again.html`.

## Assignment 4

| Requirement | Where |
|---|---|
| R1 `customers_like_this_one`: machine learning (unsupervised: nearest neighbours by cosine similarity), employees only | `agent/tools.py`; reuses `similar_customers.suggestions_for`. Names no other customer. Shows how many of the 10 most similar customers bought each product and the share of all customers; says how ties are ordered (fewer buyers overall first) and that these are patterns to try; fills the "Under the hood" table with the neighbours' similarity |
| R1 `slowing_customers`: a rule, neither ML nor AI, employees only | `agent/tools.py`, `customer_rhythm()` (the steps of `purchase_rhythm`, for whole customers). At least 5 orders; usual gap = median days between orders; days to `latest_order_date()`; a customer with no gap is left out; the 10 most overdue at or above `gaps` (1 to 5, default 2). Columns: customer, orders, usual days between, days since last, gaps overdue. Says the usual gap is a guide to who to call, not a forecast. A `gaps` value outside 1 to 5 gets "gaps must be between 1 and 5." |
| R2 Prepare me for a call: the agent (AI) | `agent/call_brief.py`: `CALL_BRIEF_INSTRUCTIONS` and `CALL_BRIEF_TOOLS`, with the reason for each tool left out written above the list. If no model is set up or it does not answer, the employee sees why, followed by each brief tool's own sentence, so the call is not prepared from nothing |
| R3 Loader | markup: `#ask-loader-template` in `customers/_customer_assistant_tab.html`; CSS: the `.dt-ask-loader` and `.dt-loader` rules in `DjangoTraders.css` (with a reduced-motion version and a dark-mode version); shown by `ShowWorking` in `agent.js` |

**Call brief tools, and why five.** `my_recent_orders` (what they buy lately), `buy_again` (what is
due), `suggest_for_customer` and `customers_like_this_one` (what to suggest, each with its own
reason) and `unusual_orders` (anything unusual). The agent loop allows at most five tool calls
(`MAX_TOOL_CALLS` in `planner.py`), so five tools lets the model call every one. Left out:
`slowing_customers` (about other customers, and it would put their names in this customer's brief),
`add_to_cart` (changes data), `recommend_for_me` (the same pairs as `suggest_for_customer`),
`forecast_my_spending` and `my_segment` (models an employee cannot check quickly on a call), and
`my_top_products` and `my_spend_by_year` (all-time totals that recent orders cover well enough).

**What the assignment still needs from you** (it cannot be done in code): run the brief for two
customers with the model, change the instructions once after reading a first brief and show before
and after, judge the check and the Compared With Chance card, take browser screenshots of every
functionality, and write the separate Word or PDF document.

## New feature: Price Watch

**Question it answers:** "Has anything I buy changed price?" A card on the customer Dashboard
lists each product the customer buys that is still on sale whose list price today differs from
what they paid on their latest order of it, biggest change first, marked up or down in words and colour.

- It is a Dashboard card, not an assistant tool, because Assignment 4 does not allow new tools or
  buttons on the Ask tab.
- Logic: `djtraders/price_watch.py` (`price_changes`, plain pandas, easy to test). Card:
  `customers/_customer_price_watch.html`, filled by `customer_dashboard`.
- Rules: prices are compared before any discount (a discount belongs to one order, not the
  product); discontinued products are skipped; changes under 0.5% (`MIN_CHANGE_PERCENT`) count as
  unchanged, so float rounding does not show up; two orders on one day use the later order.
- In the sample data, past prices may match today's. To see rows, change one product's
  `unit_price` in the database and reload the Dashboard.

---

## Project layout

```
DjangoTraders/            project settings, root URLs, the site home page
djtraders/
  models.py               the tables, plus the dashboard methods
  charts.py               DataFrames in, Plotly chart HTML out
  forms.py                customer, order and cart forms
  urls.py                 every route, by name
  views/                  one module per page type (+ access.py, controls.py, agent.py)
  agent/                  the assistant: tools, matcher, planner (agent loop), writer (checks), model, call_brief
  ml.py                   forecasting and customer segments
  recommendations.py      product pairs and lift
  similar_customers.py    nearest neighbours by cosine similarity
  buy_again.py            purchase rhythm
  price_watch.py          price changes since last order (new feature, Dashboard card)
  price_export.py         the Price Changes Excel export
  templates/djtraders/    the page and tab templates
static/common/            CSS, JavaScript (DjangoTraders.js, customers.js, employees.js, orders.js,
                          suppliers.js, agent.js, theme-init.js) and images
templates/                base.html and the site home page
test_data/                optional edge-case SQL
```

## Before submitting — a quick check

- [ ] `python manage.py runserver` starts with no errors.
- [ ] As an employee, open a customer: every Dashboard card loads and each control redraws its card.
- [ ] Open a supplier: the Dashboard and Price Changes tabs load; Export to Excel downloads a file.
- [ ] Open your own employee page: Category Mix, Products That Stand Out and Buy-Again Calls show.
- [ ] On a customer's **Ask** tab, as an employee: run *Customers like this one*, *Slowing customers*
      and *Prepare me for a call*, each by button and by a typed question; try gaps = 9 for the message.
- [ ] As a customer, the Ask tab shows none of the three employee tools.
- [ ] The loader shows while the brief is prepared and disappears when it arrives or on an error.
- [ ] `agent_settings.py` is **not** in the zip you hand in.
- [ ] Toggle dark mode on a few pages, including Recommendations and Ask.
