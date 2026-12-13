"""
Paycheck Calculator - GUI Data Entry Application (tkinter)

Form operation overview:
  1. The form shows a text box for the employee's name and two text boxes
     for numeric values (hours worked and hourly rate).
  2. The user clicks the "Calculate Pay" button.
  3. The button's handler validates the numeric boxes. If either one is not a
     valid number, a pop-up error message is shown and the handler stops
     (nothing is calculated).
  4. If the input is valid, the program calculates gross pay (with overtime
     paid at 1.5x after 40 hours) and does string manipulation on the name.
  5. The results are displayed in a label on the form.
"""

import tkinter as tk
from tkinter import messagebox


def calculate_pay():
    """Runs when the Calculate button is clicked."""

    # --- Step 1: Read the values typed into the text boxes ---
    name = name_entry.get().strip()
    hours_text = hours_entry.get().strip()
    rate_text = rate_entry.get().strip()

    # --- Step 2: Validate the text (name) box: it must not be empty ---
    if name == "":
        messagebox.showerror("Input Error", "Please enter the employee's name.")
        return  # stop here; do not proceed any further

    # --- Step 3: Validate the numeric boxes ---
    # float() raises ValueError if the text is not a number (e.g. "abc").
    # In that case a pop-up message is shown and the function stops.
    try:
        hours = float(hours_text)
        rate = float(rate_text)
    except ValueError:
        messagebox.showerror(
            "Input Error",
            "Hours worked and hourly rate must be numbers.\n"
            "Example: 38.5 and 22.75",
        )
        return  # do not proceed any further

    # Negative numbers don't make sense for hours or pay rate
    if hours < 0 or rate < 0:
        messagebox.showerror("Input Error", "Hours and rate cannot be negative.")
        return

    # --- Step 4: Calculation ---
    # Regular pay for up to 40 hours, overtime (1.5x) for hours beyond 40.
    if hours > 40:
        regular_hours = 40
        overtime_hours = hours - 40
    else:
        regular_hours = hours
        overtime_hours = 0

    regular_pay = regular_hours * rate
    overtime_pay = overtime_hours * rate * 1.5
    gross_pay = regular_pay + overtime_pay

    # --- Step 5: String manipulation ---
    # Format the name as "LAST, First" style initials example:
    # "john smith" -> "John Smith" and initials "J.S."
    pretty_name = name.title()
    initials = ".".join(word[0].upper() for word in name.split()) + "."

    # --- Step 6: Show the results on the form after the button click ---
    result_label.config(
        text=(
            f"Employee: {pretty_name} ({initials})\n"
            f"Regular pay ({regular_hours:.1f} hrs): ${regular_pay:,.2f}\n"
            f"Overtime pay ({overtime_hours:.1f} hrs): ${overtime_pay:,.2f}\n"
            f"GROSS PAY: ${gross_pay:,.2f}"
        )
    )


def clear_form():
    """Runs when the Clear button is clicked: resets every box and the output."""
    name_entry.delete(0, tk.END)
    hours_entry.delete(0, tk.END)
    rate_entry.delete(0, tk.END)
    result_label.config(text="")
    name_entry.focus()


# ---------------- Build the form (main window) ----------------
root = tk.Tk()
root.title("Paycheck Calculator")
root.geometry("380x330")
root.resizable(False, False)

# Labels and text boxes (Entry widgets) are placed in a grid layout.
tk.Label(root, text="Employee Name:").grid(row=0, column=0, padx=10, pady=10, sticky="e")
name_entry = tk.Entry(root, width=25)
name_entry.grid(row=0, column=1, padx=10, pady=10)

tk.Label(root, text="Hours Worked:").grid(row=1, column=0, padx=10, pady=10, sticky="e")
hours_entry = tk.Entry(root, width=25)
hours_entry.grid(row=1, column=1, padx=10, pady=10)

tk.Label(root, text="Hourly Rate ($):").grid(row=2, column=0, padx=10, pady=10, sticky="e")
rate_entry = tk.Entry(root, width=25)
rate_entry.grid(row=2, column=1, padx=10, pady=10)

# Buttons: "command=" connects each button click to a function above.
tk.Button(root, text="Calculate Pay", width=14, command=calculate_pay).grid(
    row=3, column=0, padx=10, pady=10
)
tk.Button(root, text="Clear", width=14, command=clear_form).grid(
    row=3, column=1, padx=10, pady=10
)

# Label used to display the calculation results
result_label = tk.Label(root, text="", justify="left", font=("Arial", 10, "bold"))
result_label.grid(row=4, column=0, columnspan=2, padx=10, pady=10)

name_entry.focus()  # put the cursor in the first box

# Start the event loop: keeps the window open and waiting for button clicks
root.mainloop()
