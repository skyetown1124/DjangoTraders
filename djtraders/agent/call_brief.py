"""
The call brief: the employee's Prepare me for a call (Assignment 4, Requirement 2).

An employee about to phone a customer presses Prepare me for a call. The language model
gets CALL_BRIEF_INSTRUCTIONS and may call only the tools named in CALL_BRIEF_TOOLS. It
gathers what it needs, writes a short brief, and the code checks every number and product
name in the brief against what the tools returned (planner.answer_with_tools does the loop
and the check).

The customer-side relatives to read first are explain_messages and draft_messages in
writer.py, and ANSWER_INSTRUCTIONS in planner.py.
"""

from . import planner
from .tools import ToolResult, get_tool

# The instructions for the model. The reader is an employee, not the customer, and the customer-side tools
# speak to the customer ("your orders"), so the instructions say what "you" means in a tool result.
CALL_BRIEF_INSTRUCTIONS = (
    "You write a call brief for an employee of a wholesale food company who is about to phone the customer whose "
    "page is open. Call every tool you are offered, once each, before you write: each one answers a part of the "
    "brief, and a brief that skips one leaves that part out. "
    "In every tool result, 'you' and 'your' mean this customer, not the employee, so write about the customer in "
    "the third person and never address the customer. "
    "The brief covers, in this order: what the customer has bought lately; what they are due to reorder; one or two "
    "products to suggest, one from suggest_for_customer with the product it goes with and one from "
    "customers_like_this_one with how many of the similar customers bought it; and anything unusual. "
    "Every product buy_again returns is already past its usual gap, so say it is due now, never that its gap has "
    "not been reached. Describe an unusual order only with the order number, date and total that unusual_orders "
    "returned, and call it recent only if that same order is among the recent orders. "
    "Suggestions are patterns in other customers' orders, so write that customers who buy one product often buy "
    "the other, never that this customer will want it. "
    "Write at most 150 words in plain sentences, with no lists, headings or bold. "
    "Use only the facts the tools returned: no number, date or product name that is not in the tool results, and no "
    "arithmetic of your own, so no totals, differences or percentages you worked out. If a tool found nothing, say "
    "so in a few words instead of guessing. Name no customer other than this one."
)

# The tools the model may call, five so that it can call every one before planner.MAX_TOOL_CALLS (5) makes it
# write. Each answers one part of the brief: recent orders (what they buy lately), buy_again (what is due),
# suggest_for_customer and customers_like_this_one (what to suggest, each with its own reason), unusual_orders
# (anything unusual). Left out: slowing_customers (a list of other customers, not about this one, and it would
# put other customers' names in a brief about this one); add_to_cart (it changes data, and the loop never
# offers a write tool anyway); recommend_for_me (the same pairs as suggest_for_customer, worded for the
# customer); forecast_my_spending and my_segment (models whose output an employee cannot check quickly on a
# call); my_top_products and my_spend_by_year (all-time totals that recent orders cover well enough for a call).
CALL_BRIEF_TOOLS = [
    "my_recent_orders",
    "buy_again",
    "suggest_for_customer",
    "customers_like_this_one",
    "unusual_orders",
]

# The question sent with the instructions when the button is pressed.
CALL_BRIEF_QUESTION = "Prepare me for a call with this customer."


def prepare_call_brief(customer, arguments=None):
    """
    The brief for the customer whose page is open, as a ToolResult: the brief is its sentence and the agent
    loop's outcome is in result.agent, so the Answer card can show the brief and the Tool Calls card each tool
    the model called and the check. Until the instructions and the tool list are written, it says so.
    """
    if not CALL_BRIEF_INSTRUCTIONS or not CALL_BRIEF_TOOLS:
        return ToolResult("This tool is not built yet. It is your job in Assignment 4.")
    outcome = planner.answer_with_tools(customer, CALL_BRIEF_QUESTION, "employee", CALL_BRIEF_INSTRUCTIONS,
                                        names=CALL_BRIEF_TOOLS)
    if outcome["text"]:
        return ToolResult(outcome["text"], agent=outcome)
    reason = outcome["note"] or "the model wrote nothing"
    return ToolResult(_without_model(customer, reason), agent=outcome)


def _without_model(customer, reason):
    """
    What the employee reads when the model is not set up or does not answer: why, then each brief tool's own
    sentence, so the call is not prepared from nothing. The sentences are the tools' own words, checked code
    with no model involved; their tables are one Run button away in the catalog.
    """
    found = []
    for name in CALL_BRIEF_TOOLS:
        tool = get_tool(name, "employee")
        if tool is None:
            continue
        result = tool.run(customer, {argument.name: argument.default for argument in tool.arguments})
        found.append(f"{tool.label}: {result.sentence}")
    return (f"The brief could not be written because {reason}. Here is what each tool found, without the language "
            "model: " + " ".join(found))
