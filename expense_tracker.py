#!/usr/bin/env python3
"""
Student Expense Tracker & Budget Analyzer
A menu-driven Python application based on the supplied project presentation.

Features:
1. Set Monthly Budget
2. Add Expense
3. View Expenses
4. Calculate Total
5. Category Spending
6. Check Remaining
7. Spending Summary
8. Exit Program

Data is stored locally in expense_tracker_data.json beside this script.
No banking connection or sensitive account credentials are used.
"""

import json
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

DATA_FILE = Path(__file__).with_name("expense_tracker_data.json")
CATEGORIES = [
    "Food", "Transport", "Education", "Accommodation",
    "Subscriptions", "Entertainment", "Shopping", "Other"
]


def load_data():
    if not DATA_FILE.exists():
        return {"monthly_budgets": {}, "expenses": []}
    try:
        with DATA_FILE.open("r", encoding="utf-8") as file:
            data = json.load(file)
        if not isinstance(data, dict):
            raise ValueError("Invalid data format")
        data.setdefault("monthly_budgets", {})
        data.setdefault("expenses", [])
        return data
    except (json.JSONDecodeError, OSError, ValueError):
        print("Warning: Could not read saved data. Starting with empty records.")
        return {"monthly_budgets": {}, "expenses": []}


def save_data(data):
    try:
        with DATA_FILE.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
    except OSError as error:
        print(f"Could not save data: {error}")


def money(value):
    return f"₹{Decimal(str(value)):,.2f}"


def current_month():
    return date.today().strftime("%Y-%m")


def get_amount(prompt):
    while True:
        raw = input(prompt).strip().replace(",", "")
        try:
            amount = Decimal(raw)
            if amount <= 0:
                print("Enter an amount greater than zero.")
                continue
            return amount.quantize(Decimal("0.01"))
        except InvalidOperation:
            print("Please enter a valid number (for example: 125.50).")


def choose_category():
    print("\nExpense categories:")
    for number, category in enumerate(CATEGORIES, start=1):
        print(f"  {number}. {category}")
    while True:
        choice = input("Choose a category number: ").strip()
        if choice.isdigit() and 1 <= int(choice) <= len(CATEGORIES):
            return CATEGORIES[int(choice) - 1]
        print(f"Enter a number from 1 to {len(CATEGORIES)}.")


def month_expenses(data, month=None):
    month = month or current_month()
    return [
        item for item in data["expenses"]
        if item.get("date", "").startswith(month)
    ]


def month_total(data, month=None):
    return sum(
        (Decimal(str(item["amount"])) for item in month_expenses(data, month)),
        Decimal("0.00")
    )


def month_budget(data, month=None):
    month = month or current_month()
    try:
        return Decimal(str(data["monthly_budgets"].get(month, "0")))
    except InvalidOperation:
        return Decimal("0")


def budget_status(spent, budget):
    if budget <= 0:
        return "BUDGET NOT SET"
    if spent < budget:
        return "UNDER BUDGET"
    if spent == budget:
        return "AT BUDGET LIMIT"
    return "OVER BUDGET"


def set_monthly_budget(data):
    month = current_month()
    print(f"\nSet budget for {month}")
    amount = get_amount("Enter your monthly budget (₹): ")
    data["monthly_budgets"][month] = str(amount)
    save_data(data)
    print(f"Monthly budget set to {money(amount)}.")


def add_expense(data):
    print("\nAdd a new expense")
    amount = get_amount("Expense amount (₹): ")
    category = choose_category()
    description = input("Description (optional): ").strip()
    if not description:
        description = category
    expense_date = input(
        f"Date [YYYY-MM-DD, Enter for today ({date.today().isoformat()})]: "
    ).strip()
    if not expense_date:
        expense_date = date.today().isoformat()
    try:
        datetime.strptime(expense_date, "%Y-%m-%d")
    except ValueError:
        print("Invalid date. Expense was not added.")
        return

    data["expenses"].append({
        "date": expense_date,
        "amount": str(amount),
        "category": category,
        "description": description
    })
    save_data(data)
    print(f"Expense of {money(amount)} added under {category}.")

    month = expense_date[:7]
    budget = month_budget(data, month)
    spent = month_total(data, month)
    if budget > 0:
        print(f"{month} spending: {money(spent)} / {money(budget)}")
        print(f"Status: {budget_status(spent, budget)}")


def view_expenses(data):
    month = input(f"Enter month YYYY-MM [current: {current_month()}]: ").strip()
    if not month:
        month = current_month()
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Use the YYYY-MM format.")
        return

    expenses = month_expenses(data, month)
    print(f"\nExpenses for {month}")
    print("-" * 78)
    if not expenses:
        print("No expenses recorded for this month.")
        return
    print(f"{'Date':<12} {'Category':<17} {'Description':<29} {'Amount':>14}")
    print("-" * 78)
    for item in sorted(expenses, key=lambda x: x.get("date", "")):
        description = item.get("description", "")[:27]
        print(
            f"{item.get('date', ''):<12} "
            f"{item.get('category', ''):<17} "
            f"{description:<29} "
            f"{money(item.get('amount', 0)):>14}"
        )
    print("-" * 78)
    print(f"{'Total':>63} {money(month_total(data, month)):>14}")


def calculate_total(data):
    month = current_month()
    total = month_total(data, month)
    print(f"\nTotal expenditure for {month}: {money(total)}")


def category_spending(data):
    month = input(f"Enter month YYYY-MM [current: {current_month()}]: ").strip()
    if not month:
        month = current_month()
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Use the YYYY-MM format.")
        return

    totals = {category: Decimal("0.00") for category in CATEGORIES}
    for item in month_expenses(data, month):
        category = item.get("category", "Other")
        if category not in totals:
            totals[category] = Decimal("0.00")
        totals[category] += Decimal(str(item["amount"]))

    print(f"\nCategory spending for {month}")
    print("-" * 43)
    found = False
    for category, total in sorted(totals.items(), key=lambda pair: pair[1], reverse=True):
        if total > 0:
            found = True
            print(f"{category:<22} {money(total):>18}")
    if not found:
        print("No expenses recorded for this month.")
    print("-" * 43)
    print(f"{'Total':<22} {money(sum(totals.values())):>18}")


def check_remaining(data):
    month = current_month()
    budget = month_budget(data, month)
    spent = month_total(data, month)
    print(f"\nBudget status for {month}")
    print(f"Monthly budget : {money(budget) if budget > 0 else 'Not set'}")
    print(f"Total spent    : {money(spent)}")
    if budget <= 0:
        print("Set a monthly budget to see your remaining balance.")
        return
    remaining = budget - spent
    if remaining >= 0:
        print(f"Remaining      : {money(remaining)}")
    else:
        print(f"Over budget by : {money(abs(remaining))}")
    print(f"Status         : {budget_status(spent, budget)}")


def spending_summary(data):
    month = input(f"Enter month YYYY-MM [current: {current_month()}]: ").strip()
    if not month:
        month = current_month()
    try:
        datetime.strptime(month, "%Y-%m")
    except ValueError:
        print("Use the YYYY-MM format.")
        return

    expenses = month_expenses(data, month)
    spent = month_total(data, month)
    budget = month_budget(data, month)
    print(f"\n{'=' * 48}")
    print(f"       STUDENT SPENDING SUMMARY — {month}")
    print(f"{'=' * 48}")
    print(f"Number of expenses : {len(expenses)}")
    print(f"Total expenditure : {money(spent)}")
    print(f"Monthly budget    : {money(budget) if budget > 0 else 'Not set'}")
    if budget > 0:
        balance = budget - spent
        if balance >= 0:
            print(f"Remaining balance : {money(balance)}")
        else:
            print(f"Amount over budget: {money(abs(balance))}")
        print(f"Budget status     : {budget_status(spent, budget)}")

    if expenses:
        totals = {}
        for item in expenses:
            category = item.get("category", "Other")
            totals[category] = totals.get(category, Decimal("0.00")) + Decimal(str(item["amount"]))
        top_category = max(totals, key=totals.get)
        print(f"Highest category  : {top_category} ({money(totals[top_category])})")
        print("\nCategory breakdown:")
        for category, total in sorted(totals.items(), key=lambda pair: pair[1], reverse=True):
            percentage = (total / spent * 100) if spent else Decimal("0")
            print(f"  {category:<19} {money(total):>12}  ({percentage:.1f}%)")
    else:
        print("No expenses recorded for this month.")
    print(f"{'=' * 48}")


def main():
    data = load_data()
    actions = {
        "1": set_monthly_budget,
        "2": add_expense,
        "3": view_expenses,
        "4": calculate_total,
        "5": category_spending,
        "6": check_remaining,
        "7": spending_summary,
    }

    print("\n" + "=" * 48)
    print("       STUDENT EXPENSE TRACKER")
    print("          & BUDGET ANALYZER")
    print("=" * 48)

    while True:
        print("\nMAIN MENU")
        print("1. Set Monthly Budget")
        print("2. Add Expense")
        print("3. View Expenses")
        print("4. Calculate Total")
        print("5. Category Spending")
        print("6. Check Remaining")
        print("7. Spending Summary")
        print("8. Exit Program")

        choice = input("\nEnter your choice (1-8): ").strip()
        if choice == "8":
            print("Your records are saved. Thank you for using the tracker!")
            break
        action = actions.get(choice)
        if action:
            action(data)
        else:
            print("Invalid choice. Please enter a number from 1 to 8.")


if __name__ == "__main__":
    main()