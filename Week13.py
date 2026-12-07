"""
Session 13 - Inheritance Exercise
Based on Session 12 (Classes and Objects). Chosen class: Employee

Demonstrates:
    1. Inheritance       - Manager inherits from Employee
    2. A new method      - Manager.add_team_member(), get_team_size(), display_team()
    3. Method overriding - Manager.__str__() overrides Employee.__str__()
    4. Working demo      - instantiate Manager, add data, display with class methods
"""


# ---------------------------------------------------------------------------
# Employee (base class - carried over from Session 12)
# ---------------------------------------------------------------------------
class Employee:
    def __init__(self, name="", id_number=0, department="", position=""):
        self._name = name
        self._id_number = id_number
        self._department = department
        self._position = position

    # Accessors
    def get_name(self):
        return self._name

    def get_id_number(self):
        return self._id_number

    def get_department(self):
        return self._department

    def get_position(self):
        return self._position

    # Mutators
    def set_name(self, name):
        self._name = name

    def set_id_number(self, id_number):
        self._id_number = id_number

    def set_department(self, department):
        self._department = department

    def set_position(self, position):
        self._position = position

    def __str__(self):
        return (f"{self._name:<15}{self._id_number:<12}"
                f"{self._department:<15}{self._position}")


# ---------------------------------------------------------------------------
# Manager (derived class)
# ---------------------------------------------------------------------------
class Manager(Employee):
    """A Manager is an Employee who also oversees a team of employees."""

    def __init__(self, name="", id_number=0, department="", position="Manager"):
        # Inheritance: reuse the Employee constructor
        super().__init__(name, id_number, department, position)
        self._team = []  # list of Employee objects managed by this person

    # ---- New methods (design choice) ----
    def add_team_member(self, employee):
        """Add an Employee to this manager's team (no duplicate ID numbers)."""
        for member in self._team:
            if member.get_id_number() == employee.get_id_number():
                print(f"{employee.get_name()} is already on "
                      f"{self._name}'s team.")
                return
        self._team.append(employee)
        print(f"{employee.get_name()} added to {self._name}'s team.")

    def get_team_size(self):
        """Return the number of employees on the team."""
        return len(self._team)

    def display_team(self):
        """Print every employee on the manager's team."""
        print(f"\nTeam managed by {self._name}:")
        if not self._team:
            print("  (no team members)")
            return
        print(f"  {'Name':<15}{'ID Number':<12}{'Department':<15}{'Position'}")
        print("  " + "-" * 55)
        for member in self._team:
            print(f"  {member}")

    # ---- Overridden method ----
    def __str__(self):
        """Override Employee.__str__ to also show the team size."""
        return f"{super().__str__()}  [Team size: {self.get_team_size()}]"


# ---------------------------------------------------------------------------
# Main program - demonstrate that the inherited class works
# ---------------------------------------------------------------------------
def main():
    # Regular employees (same data as Session 12)
    employee1 = Employee("Susan Meyers", 47899, "Accounting", "Vice President")
    employee2 = Employee("Mark Jones", 39119, "IT", "Programmer")
    employee3 = Employee("Joy Rogers", 81774, "Manufacturing", "Engineer")

    print("=" * 70)
    print("BASE CLASS: Employee")
    print("=" * 70)
    print(f"{'Name':<15}{'ID Number':<12}{'Department':<15}{'Position'}")
    print("-" * 60)
    for emp in (employee1, employee2, employee3):
        print(emp)

    # Instantiate the derived class (Manager)
    manager = Manager("Linda Carter", 10001, "IT", "IT Manager")

    print("\n" + "=" * 70)
    print("DERIVED CLASS: Manager")
    print("=" * 70)

    # Add data using the new method
    manager.add_team_member(employee2)
    manager.add_team_member(employee3)
    manager.add_team_member(employee2)  # duplicate - should be rejected

    # Use inherited mutators/accessors
    manager.set_department("IT Services")
    print(f"\nInherited accessor get_name(): {manager.get_name()}")

    # Display using the overridden __str__ and the new display_team()
    print("\nManager record (overridden __str__):")
    print(f"{'Name':<15}{'ID Number':<12}{'Department':<15}{'Position'}")
    print("-" * 60)
    print(manager)

    manager.display_team()

    # Compare: base-class version vs overridden version
    print("\nSame object, base-class __str__ vs. overridden __str__:")
    print("  Employee.__str__ :", Employee.__str__(manager))
    print("  Manager.__str__  :", manager)


if __name__ == "__main__":
    main()