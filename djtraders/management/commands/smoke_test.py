"""
python manage.py smoke_test -- checks the whole site against the real database, the way the pipeline
(.github/workflows/ci.yml) does on every push, and the same way on your own computer or Codespace.

It opens every page and tab as the right kind of user and runs the Assignment 4 pieces:

  * the assistant's registry is exactly the starter's (Assignment 4 allows no new tools or buttons)
  * customers_like_this_one and slowing_customers, by button and by typed question, for an employee
  * an out-of-range number of gaps gets "gaps must be between 1 and 5."
  * a customer can neither see nor call the employee tools
  * Prepare me for a call: with no language model set up, the employee still gets each tool's findings
  * the loader's template is on the Ask tab, and the Price Watch card is on the Dashboard
  * the Assignment 3 tabs (supplier Dashboard, Price Changes, the Excel export) and dashboards

Nothing is written to the database: every request only reads, and the "login" is a session the test
sets up itself. It needs no language model; any AGENT_MODEL_* setting is ignored while it runs, so the
result is the same with or without a key. It exits with an error when any check fails.
"""

import os

from django.core.management.base import BaseCommand, CommandError
from django.db.models import Count
from django.test import Client
from django.test.utils import setup_test_environment
from django.urls import reverse

from djtraders.agent import tools
from djtraders.models import Customer, Employee, Supplier

# The tools the Assignment 4 starter registered, in order. Assignment 4 allows none to be added,
# renamed or switched off, so the registry must match this list exactly.
STARTER_TOOLS = [
    "my_top_products", "my_spend_by_year", "recommend_for_me", "buy_again", "my_recent_orders",
    "forecast_my_spending", "my_segment", "unusual_orders", "add_to_cart", "suggest_for_customer",
    "customers_like_this_one", "slowing_customers", "prepare_me_for_a_call",
]
EMPLOYEE_TOOLS = ["suggest_for_customer", "customers_like_this_one", "slowing_customers", "prepare_me_for_a_call"]
NOT_BUILT = "This tool is not built yet"


class Command(BaseCommand):
    help = "Checks every page and the Assignment 4 tools against the real database (read only)."

    def handle(self, *args, **options):
        # Run without a language model, so the result does not depend on a key or a network.
        for name in ("AGENT_MODEL_URL", "AGENT_MODEL_NAME", "AGENT_MODEL_KEY", "AGENT_MODEL_TIMEOUT"):
            os.environ.pop(name, None)
        setup_test_environment()  # lets the test client use the host name "testserver"
        self.failures = []
        self.passed = 0

        customer, employee, supplier = self.pick_people()
        self.stdout.write(f"Customer {customer.customer_id} ({customer.company_name}), "
                          f"employee {employee.employee_id} ({employee.first_name} {employee.last_name}), "
                          f"supplier {supplier.supplier_id} ({supplier.company_name})\n")

        self.check_registry()
        self.check_employee_pages(customer, employee, supplier)
        self.check_employee_assistant(customer, employee)
        self.check_customer_cannot_use_employee_tools(customer)

        self.stdout.write("")
        if self.failures:
            for failure in self.failures:
                self.stdout.write(self.style.ERROR(f"FAIL  {failure}"))
            raise CommandError(f"{len(self.failures)} check(s) failed, {self.passed} passed.")
        self.stdout.write(self.style.SUCCESS(f"All {self.passed} checks passed."))

    # region Helpers
    def expect(self, ok, label):
        """Records one check and prints it."""
        if ok:
            self.passed += 1
            self.stdout.write(f"  ok    {label}")
        else:
            self.failures.append(label)
            self.stdout.write(self.style.ERROR(f"  FAIL  {label}"))

    def page(self, client, url, label, contains=(), absent=(), status=200, method="get", data=None):
        """Fetches url and checks its status and text. Returns the response text ("" on an error)."""
        try:
            response = getattr(client, method)(url, data or {})
        except Exception as error:  # a crash in a view is exactly what the smoke test is for
            self.expect(False, f"{label}: raised {type(error).__name__}: {error}")
            return ""
        self.expect(response.status_code == status, f"{label}: status {response.status_code} (expected {status})")
        text = response.content.decode("utf-8", errors="replace") if response.get("Content-Type", "").startswith("text") else ""
        for snippet in contains:
            self.expect(snippet in text, f"{label}: shows {snippet!r}")
        for snippet in absent:
            self.expect(snippet not in text, f"{label}: does not show {snippet!r}")
        return text

    @staticmethod
    def client_as(**session_values):
        """A test client whose session holds these values, as the login pages would set them."""
        client = Client()
        session = client.session
        for key, value in session_values.items():
            session[key] = value
        session.save()
        return client

    @staticmethod
    def pick_people():
        """The customer with the most placed orders, the employee who handled the most orders, and the supplier with the most products."""
        customer = (Customer.objects.filter(order__order_date__isnull=False)
                    .annotate(placed=Count("order")).order_by("-placed").first())
        employee = (Employee.objects.filter(order__order_date__isnull=False)
                    .annotate(handled=Count("order")).order_by("-handled").first())
        supplier = Supplier.objects.annotate(items=Count("product")).order_by("-items").first()
        if not (customer and employee and supplier):
            raise CommandError("The database has no placed orders or suppliers: load the DjangoTraders data first.")
        return customer, employee, supplier
    # endregion

    # region The checks
    def check_registry(self):
        self.stdout.write("The assistant's registry")
        names = [tool.name for tool in tools.TOOL_LIST]
        self.expect(names == STARTER_TOOLS, "the registry holds exactly the starter's tools, in order")
        self.expect(all(tools.TOOLS_ON.get(name) for name in STARTER_TOOLS), "every starter tool is switched on")
        self.expect(set(tools.TOOLS_ON) == set(STARTER_TOOLS), "no extra on/off switches")
        for name in EMPLOYEE_TOOLS:
            self.expect(tools.get_tool(name, "customer") is None, f"{name} cannot be fetched for a customer")
        slowing = tools.get_tool("slowing_customers", "employee")
        _, errors = tools.clean_arguments(slowing, {"gaps": 9})
        self.expect(errors == ["gaps must be between 1 and 5."], "gaps = 9 is refused with the range message")

    def check_employee_pages(self, customer, employee, supplier):
        self.stdout.write("\nPages and tabs, as an employee")
        client = self.client_as(current_user=employee.employee_id)
        cid, sid, eid = customer.customer_id, supplier.supplier_id, employee.employee_id
        self.page(client, reverse("djtraders:home"), "home page")
        self.page(client, reverse("djtraders:product_list"), "product list")
        self.page(client, reverse("djtraders:customer_detail", args=[cid]), "customer page")
        self.page(client, reverse("djtraders:customer_dashboard", args=[cid]), "customer Dashboard tab",
                  contains=["Buy It Again", "Price Watch"])
        self.page(client, reverse("djtraders:customer_recommendations", args=[cid]), "customer Recommendations tab",
                  contains=["Compared With Chance"])
        self.page(client, reverse("djtraders:customer_info", args=[cid]), "customer Info tab")
        self.page(client, reverse("djtraders:customer_orders", args=[cid]), "customer Order History tab")
        self.page(client, reverse("djtraders:customer_ask", args=[cid]), "customer Ask tab (employee)",
                  contains=['id="ask-loader-template"', 'data-tool="slowing_customers"',
                            'data-tool="customers_like_this_one"', 'data-tool="prepare_me_for_a_call"'])
        self.page(client, reverse("djtraders:employee_me"), "employee's own page", status=200)
        self.page(client, reverse("djtraders:employee_dashboard", args=[eid]), "employee Dashboard tab")
        self.page(client, reverse("djtraders:employee_info", args=[eid]), "employee Info tab")
        self.page(client, reverse("djtraders:supplier_detail", args=[sid]), "supplier page")
        self.page(client, reverse("djtraders:supplier_info", args=[sid]), "supplier Info tab")
        self.page(client, reverse("djtraders:supplier_orders", args=[sid]), "supplier Order History tab")
        self.page(client, reverse("djtraders:supplier_products", args=[sid]), "supplier Product Revenue tab")
        self.page(client, reverse("djtraders:supplier_dashboard", args=[sid]), "supplier Dashboard tab (Assignment 3)")
        self.page(client, reverse("djtraders:supplier_prices", args=[sid]), "supplier Price Changes tab (Assignment 3)")
        self.page(client, reverse("djtraders:supplier_prices_grid", args=[sid]), "supplier price grid")
        try:
            export = client.get(reverse("djtraders:supplier_prices_export", args=[sid]))
            self.expect(export.status_code == 200 and "spreadsheetml" in export.get("Content-Type", ""),
                       "supplier Excel export downloads an .xlsx")
        except Exception as error:
            self.expect(False, f"supplier Excel export: raised {type(error).__name__}: {error}")

    def check_employee_assistant(self, customer, employee):
        self.stdout.write("\nAssignment 4 tools, as an employee")
        client = self.client_as(current_user=employee.employee_id)
        url = reverse("djtraders:customer_ask_answer", args=[customer.customer_id])

        def button(name, contains, label):
            text = self.page(client, url, label, method="post", data={"tool": name, "example": ""}, contains=contains)
            self.expect(NOT_BUILT not in text, f"{label}: is built")
            return text

        def typed(question, contains, label):
            text = self.page(client, url, label, method="post", data={"question": question}, contains=contains)
            self.expect(NOT_BUILT not in text, f"{label}: is built")

        like = ["patterns to try"]
        if "Nothing to suggest" in button("customers_like_this_one", [], "customers_like_this_one by button"):
            like = ["Nothing to suggest"]
        typed("What do customers like this customer buy?", like, "customers_like_this_one by typed question (1)")
        typed("Which products do similar customers buy that this customer hasn't bought?", like,
              "customers_like_this_one by typed question (2)")

        slowing = ["guide to who to call"]
        if "No customer with at least" in button("slowing_customers", [], "slowing_customers by button"):
            slowing = ["No customer with at least"]
        typed("Which customers are slowing down?", slowing, "slowing_customers by typed question (1)")
        typed("Which customers have stopped ordering?", slowing, "slowing_customers by typed question (2)")
        typed("Which customers are slowing down by 9 gaps?", ["gaps must be between 1 and 5."],
              "an out-of-range number of gaps gets the message")

        button("prepare_me_for_a_call", ["The brief could not be written because", "Recent orders"],
               "Prepare me for a call with no model: the employee still sees what each tool found")

    def check_customer_cannot_use_employee_tools(self, customer):
        self.stdout.write("\nEmployee tools, as a customer")
        client = self.client_as(customer_id=customer.customer_id)
        self.page(client, reverse("djtraders:customer_ask", args=[customer.customer_id]), "customer's own Ask tab",
                  contains=['id="ask-loader-template"'],
                  absent=[f'data-tool="{name}"' for name in EMPLOYEE_TOOLS])
        url = reverse("djtraders:customer_ask_answer", args=[customer.customer_id])
        self.page(client, url, "a customer pressing slowing_customers gets no result", method="post",
                  data={"tool": "slowing_customers", "example": ""},
                  absent=["guide to who to call", "gaps overdue"])
        self.page(client, url, "a customer typing an employee question gets no employee tool", method="post",
                  data={"question": "Which customers are slowing down?"},
                  absent=["guide to who to call", "gaps overdue"])
    # endregion
