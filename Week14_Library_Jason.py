import json

# Step 2: load the JSON file into a Python structure (dict containing a list of dicts)
with open("books.json", "r", encoding="utf-8") as f:
    data = json.load(f)

books = data["books"]

# Display the contents of the file
print("Books in books.json:")
print("-" * 60)
for book in books:
    print(f"{book['title']} | {book['author']} | {book['year']}")
print("-" * 60)

# Steps 3-5: prompt repeatedly and search
while True:
    query = input("\nEnter a book title (or 'quit' to exit): ").strip()
    if query.lower() == "quit":
        print("Goodbye!")
        break

    found = None
    for book in books:
        if book["title"].lower() == query.lower():  # case-insensitive match
            found = book
            break

    if found:
        print(f"Title:  {found['title']}")
        print(f"Author: {found['author']}")
        print(f"Year:   {found['year']}")
    else:
        print(f"'{query}' - title not found")